using System.Net;
using System.Text.Json;
using Countersign.Api.Data;
using Countersign.Api.Suggestions;

namespace Countersign.Api.Extraction;

/// <summary>The extraction service is not reachable or reported an error.</summary>
public sealed class ExtractionServiceException(string message, Exception? inner = null)
    : Exception(message, inner)
{
    /// <summary>The model was never asked, so the same request can work later.</summary>
    public bool CanRetry { get; init; }
}

public sealed record ExtractedSuggestion(
    Entry Entry, string Evidence, double Confidence, FactCheck FactCheck);

public sealed record ExtractionResult(string Model, IReadOnlyList<ExtractedSuggestion> Suggestions);

public sealed class ExtractionClient(HttpClient http)
{
    /// <summary>Longer than the timeout of the service for Ollama, so that its error arrives here.</summary>
    public static readonly TimeSpan Timeout = TimeSpan.FromMinutes(11);

    public async Task<ExtractionResult> ExtractAsync(string text, CancellationToken ct)
    {
        var body = await PostAsync("extractions", JsonContent.Create(new { text }), ct);
        try
        {
            var result = JsonSerializer.Deserialize<ExtractionResult>(body, AppJson.Options)
                ?? throw new JsonException("The answer is null.");
            // The serializer checks properties for null, but not the elements of a list.
            if (result.Suggestions.Any(suggestion =>
                suggestion is null || suggestion.FactCheck.Problems.Any(problem => problem is null)))
            {
                throw new JsonException("A list contains null.");
            }

            return result;
        }
        // NotSupportedException: an entry without a type.
        catch (Exception error) when (error is JsonException or NotSupportedException)
        {
            throw new ExtractionServiceException(
                $"The answer of the extraction service is invalid: {error.Message}", error);
        }
    }

    public Task LoadModelAsync(CancellationToken ct) => PostAsync("model/load", content: null, ct);

    private async Task<string> PostAsync(string path, HttpContent? content, CancellationToken ct)
    {
        try
        {
            using var response = await http.PostAsync(new Uri(path, UriKind.Relative), content, ct);
            if (!response.IsSuccessStatusCode)
            {
                throw new ExtractionServiceException(await ReadReasonAsync(response, ct))
                {
                    CanRetry = response.StatusCode == HttpStatusCode.ServiceUnavailable,
                };
            }

            return await response.Content.ReadAsStringAsync(ct);
        }
        catch (HttpRequestException error)
        {
            throw new ExtractionServiceException(
                $"The extraction service is not reachable: {error.Message}", error)
            {
                // A connection that is lost later does not count: the dictation can be the cause.
                CanRetry = error.HttpRequestError == HttpRequestError.ConnectionError,
            };
        }
        catch (OperationCanceledException error) when (!ct.IsCancellationRequested)
        {
            throw new ExtractionServiceException("The extraction service did not answer in time.", error);
        }
    }

    private static async Task<string> ReadReasonAsync(HttpResponseMessage response, CancellationToken ct)
    {
        var body = await response.Content.ReadAsStringAsync(ct);
        try
        {
            using var json = JsonDocument.Parse(body);
            if (json.RootElement.ValueKind == JsonValueKind.Object
                && json.RootElement.TryGetProperty("detail", out var detail)
                && detail.ValueKind == JsonValueKind.String)
            {
                return detail.GetString()!;
            }
        }
        catch (JsonException)
        {
            // Not written by the service itself, for example a plain "Internal Server Error".
        }

        return $"The extraction service answered {(int)response.StatusCode}.";
    }
}
