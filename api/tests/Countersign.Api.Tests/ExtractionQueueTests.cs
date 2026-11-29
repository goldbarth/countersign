using System.Diagnostics;
using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using Countersign.Api.Dictations;
using Xunit;

namespace Countersign.Api.Tests;

public sealed class ExtractionQueueTests
{
    private const string Answer = """
        {"model":"some-model","suggestions":[
          {"entry":{"resource_type":"Observation","name":"Fieber","presence":"absent",
                    "value":null,"unit":null},
           "evidence":"Kein Fieber","confidence":0.75,
           "fact_check":{"status":"supported","problems":[],"start":0,"end":11}},
          {"entry":{"resource_type":"MedicationStatement","name":"ASS","status":"not-taken",
                    "dose":"100","dose_unit":"mg","frequency":null,"duration":null},
           "evidence":"ASS","confidence":0.5,
           "fact_check":{"status":"unsupported","problems":["dose_not_in_evidence"],
                         "start":13,"end":16}}]}
        """;

    private static readonly Uri Dictations = new("/dictations", UriKind.Relative);

    [DatabaseFact]
    public async Task Suggestions_appear_all_at_once_when_the_extraction_is_done()
    {
        var answer = new TaskCompletionSource<HttpResponseMessage>();
        using var service = new FakeExtractionService(_ => answer.Task);
        await using var database = await TestDatabase.CreateAsync(service);
        using var client = database.CreateClient();

        var id = await CreateAsync(client, "Kein Fieber. ASS.");
        var running = await WaitForAsync(client, id, "running");

        Assert.Equal("Kein Fieber. ASS.", running.GetProperty("text").GetString());
        Assert.Equal(JsonValueKind.Null, running.GetProperty("suggestions").ValueKind);

        answer.SetResult(FakeExtractionService.Json(Answer));
        var ready = await WaitForAsync(client, id, "ready");

        Assert.Equal("some-model", ready.GetProperty("model").GetString());
        var suggestions = ready.GetProperty("suggestions").EnumerateArray().ToList();
        var expected = JsonDocument.Parse(Answer).RootElement.GetProperty("suggestions");
        Assert.Equal(expected.GetArrayLength(), suggestions.Count);
        foreach (var (wanted, actual) in expected.EnumerateArray().Zip(suggestions))
        {
            Assert.NotEqual(Guid.Empty, actual.GetProperty("id").GetGuid());
            foreach (var field in wanted.EnumerateObject())
            {
                Assert.True(
                    JsonElement.DeepEquals(field.Value, actual.GetProperty(field.Name)),
                    $"{field.Name} is {actual.GetProperty(field.Name)}");
            }
        }
    }

    [DatabaseFact]
    public async Task Extractions_run_one_at_a_time_and_oldest_first_even_if_the_api_runs_twice()
    {
        var active = 0;
        var mostActive = 0;
        using var service = new FakeExtractionService(async _ =>
        {
            mostActive = Math.Max(mostActive, Interlocked.Increment(ref active));
            await Task.Delay(100);
            Interlocked.Decrement(ref active);
            return FakeExtractionService.Json(Answer);
        });
        await using var database = await TestDatabase.CreateAsync(service);
        string[] texts = ["Erstes", "Zweites", "Drittes", "Viertes"];
        var created = DateTimeOffset.UtcNow;
        var dictations = texts
            .Select((text, index) => new Dictation { Text = text, CreatedAt = created.AddSeconds(index) })
            .ToList();
        await database.ChangeAsync(context =>
        {
            context.AddRange(dictations);
            return context.SaveChangesAsync();
        });

        using var client = database.CreateClient();
        await using var second = database.WithWebHostBuilder(_ => { });
        using var secondClient = second.CreateClient();
        foreach (var dictation in dictations)
        {
            await WaitForAsync(client, dictation.Id, "ready");
        }

        Assert.Equal(texts, service.Texts);
        Assert.Equal(1, mostActive);
    }

    [DatabaseTheory]
    [InlineData("""{"detail":"Ollama answered 404"}""", HttpStatusCode.BadGateway, "Ollama answered 404")]
    [InlineData("""{"model":"m"}""", HttpStatusCode.OK, "invalid")]
    // PostgreSQL cannot store this character. Trying again would block the queue forever.
    [InlineData("""{"model":"\u0000","suggestions":[]}""", HttpStatusCode.OK, "could not be stored")]
    public async Task Failed_extraction_shows_its_reason_and_does_not_block_the_next_one(
        string body, HttpStatusCode status, string reason)
    {
        using var service = new FakeExtractionService(text => text == "Fehler"
            ? FakeExtractionService.Json(body, status)
            : FakeExtractionService.Json(Answer));
        await using var database = await TestDatabase.CreateAsync(service);
        using var client = database.CreateClient();

        var failing = await CreateAsync(client, "Fehler");
        var next = await CreateAsync(client, "Kein Fieber. ASS.");

        var failed = await WaitForAsync(client, failing, "failed");
        Assert.Contains(reason, failed.GetProperty("error").GetString(), StringComparison.Ordinal);
        Assert.Equal(JsonValueKind.Null, failed.GetProperty("suggestions").ValueKind);
        await WaitForAsync(client, next, "ready");
        Assert.Equal(["Fehler", "Kein Fieber. ASS."], service.Texts);
    }

    [DatabaseFact]
    public async Task Dictation_keeps_its_place_until_the_model_is_available()
    {
        var calls = 0;
        using var service = new FakeExtractionService(_ => Interlocked.Increment(ref calls) switch
        {
            1 => Task.FromException<HttpResponseMessage>(
                new HttpRequestException(HttpRequestError.ConnectionError, "connection refused")),
            2 => Task.FromResult(FakeExtractionService.Json(
                """{"detail":"Ollama is not reachable"}""", HttpStatusCode.ServiceUnavailable)),
            _ => Task.FromResult(FakeExtractionService.Json(Answer)),
        });
        await using var database = await TestDatabase.CreateAsync(service);
        using var client = database.CreateClient();

        var first = await CreateAsync(client, "Erstes");
        var second = await CreateAsync(client, "Zweites");

        var ready = await WaitForAsync(client, first, "ready");
        Assert.Equal(JsonValueKind.Null, ready.GetProperty("error").ValueKind);
        await WaitForAsync(client, second, "ready");
        Assert.Equal(["Erstes", "Erstes", "Erstes", "Zweites"], service.Texts);
    }

    [DatabaseFact]
    public async Task Interrupted_extraction_starts_again_after_a_restart()
    {
        using var service = new FakeExtractionService(_ => FakeExtractionService.Json(Answer));
        await using var database = await TestDatabase.CreateAsync(service);
        var interrupted = new Dictation
        {
            Text = "Kein Fieber. ASS.",
            Status = DictationStatus.Running,
            CreatedAt = DateTimeOffset.UtcNow,
        };
        await database.ChangeAsync(context =>
        {
            context.Add(interrupted);
            return context.SaveChangesAsync();
        });

        using var client = database.CreateClient();

        await WaitForAsync(client, interrupted.Id, "ready");
    }

    [DatabaseFact]
    public async Task Api_creates_its_database_before_it_accepts_the_first_dictation()
    {
        using var service = new FakeExtractionService(_ => FakeExtractionService.Json(Answer));
        await using var database = new TestDatabase(service);
        using var client = database.CreateClient();

        // Without waiting or trying again: a dictation must not get lost on the first start.
        using var response = await client.PostAsJsonAsync(Dictations, new { text = "Kein Fieber. ASS." });

        Assert.Equal(HttpStatusCode.Accepted, response.StatusCode);
    }

    private static async Task<Guid> CreateAsync(HttpClient client, string text)
    {
        using var response = await client.PostAsJsonAsync(Dictations, new { text });
        Assert.Equal(HttpStatusCode.Accepted, response.StatusCode);
        var created = await response.Content.ReadFromJsonAsync<JsonElement>();
        return created.GetProperty("id").GetGuid();
    }

    private static async Task<JsonElement> WaitForAsync(HttpClient client, Guid id, string expected)
    {
        string? status = null;
        for (var waited = Stopwatch.StartNew(); waited.Elapsed < TimeSpan.FromSeconds(5);)
        {
            var dictation = await client.GetFromJsonAsync<JsonElement>(
                new Uri($"/dictations/{id}", UriKind.Relative));
            status = dictation.GetProperty("status").GetString();
            if (status == expected)
            {
                return dictation;
            }

            await Task.Delay(20);
        }

        Assert.Fail($"The dictation should be {expected}, but it is still {status}.");
        return default;
    }
}
