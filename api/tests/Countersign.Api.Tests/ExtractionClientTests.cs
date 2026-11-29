using System.Net;
using System.Text.Json;
using Countersign.Api.Extraction;
using Countersign.Api.Suggestions;
using Xunit;

namespace Countersign.Api.Tests;

public sealed class ExtractionClientTests
{
    [Fact]
    public async Task Extract_sends_the_text_and_reads_every_type_of_entry()
    {
        // The type comes last in one entry, as it can after PostgreSQL has sorted the keys.
        using var service = new FakeExtractionService(_ => Json("""
            {"model":"some-model","suggestions":[
              {"entry":{"resource_type":"Condition","name":"COPD","verification_status":"refuted",
                        "clinical_status":null},
               "evidence":"keine COPD","confidence":0.5,
               "fact_check":{"status":"supported","problems":[],"start":0,"end":10}},
              {"entry":{"name":"ASS","status":"not-taken","dose":"100","dose_unit":"mg",
                        "frequency":null,"duration":null,"resource_type":"MedicationStatement"},
               "evidence":"ASS","confidence":1,
               "fact_check":{"status":"unsupported","problems":["dose_not_in_evidence"],
                             "start":null,"end":null}},
              {"entry":{"resource_type":"Observation","name":"Fieber","presence":"absent",
                        "value":null,"unit":null},
               "evidence":"kein Fieber","confidence":0.9,
               "fact_check":{"status":"supported","problems":[],"start":12,"end":23}}]}
            """));

        var result = await service.CreateClient().ExtractAsync("Größe 164 cm.", CancellationToken.None);

        Assert.Equal(["Größe 164 cm."], service.Texts);
        Assert.Equal("some-model", result.Model);
        Assert.Equal(
            [
                new Condition
                {
                    Name = "COPD",
                    VerificationStatus = VerificationStatus.Refuted,
                    ClinicalStatus = null,
                },
                new MedicationStatement
                {
                    Name = "ASS",
                    Status = MedicationStatus.NotTaken,
                    Dose = "100",
                    DoseUnit = "mg",
                    Frequency = null,
                    Duration = null,
                },
                new Observation { Name = "Fieber", Presence = Presence.Absent, Value = null, Unit = null },
            ],
            result.Suggestions.Select(suggestion => suggestion.Entry));
        Assert.Equal((12, 23), (result.Suggestions[2].FactCheck.Start, result.Suggestions[2].FactCheck.End));
        Assert.Equal(["dose_not_in_evidence"], result.Suggestions[1].FactCheck.Problems);
    }

    [Theory]
    [InlineData("no json")]
    [InlineData("null")]
    [InlineData("""{"model":"m"}""")]
    [InlineData("""{"model":"m","suggestions":[null]}""")]
    [InlineData("""
        {"model":"m","suggestions":[
          {"entry":{"resource_type":"Observation","name":"x","presence":"absent","value":null,"unit":null},
           "evidence":"x","confidence":1,
           "fact_check":{"status":"supported","problems":[null],"start":0,"end":1}}]}
        """)]
    [InlineData("""{"model":"m","suggestions":[],"new_field":1}""")]
    [InlineData("""{"model":"m","suggestions":[{"entry":{"resource_type":"Allergy","name":"x"}}]}""")]
    public async Task Invalid_answer_is_an_error_that_is_not_retried(string body)
    {
        using var service = new FakeExtractionService(_ => Json(body));

        var error = await Assert.ThrowsAsync<ExtractionServiceException>(
            () => service.CreateClient().ExtractAsync("Text", CancellationToken.None));

        Assert.False(error.CanRetry);
        Assert.Contains("invalid", error.Message, StringComparison.Ordinal);
    }

    [Theory]
    [InlineData(HttpStatusCode.ServiceUnavailable, true)]
    [InlineData(HttpStatusCode.BadGateway, false)]
    [InlineData(HttpStatusCode.InternalServerError, false)]
    public async Task Only_an_unavailable_model_can_be_retried(HttpStatusCode status, bool canRetry)
    {
        using var service = new FakeExtractionService(_ => Json("""{"detail":"the reason"}""", status));

        var error = await Assert.ThrowsAsync<ExtractionServiceException>(
            () => service.CreateClient().ExtractAsync("Text", CancellationToken.None));

        Assert.Equal((canRetry, "the reason"), (error.CanRetry, error.Message));
    }

    [Theory]
    [InlineData(HttpRequestError.ConnectionError, true)]
    // The service stopped during the extraction. The dictation itself can be the cause.
    [InlineData(HttpRequestError.ResponseEnded, false)]
    public async Task Only_a_failed_connection_can_be_retried(HttpRequestError reason, bool canRetry)
    {
        using var service = new FakeExtractionService(
            _ => Task.FromException<HttpResponseMessage>(new HttpRequestException(reason, "lost")));

        var error = await Assert.ThrowsAsync<ExtractionServiceException>(
            () => service.CreateClient().ExtractAsync("Text", CancellationToken.None));

        Assert.Equal(canRetry, error.CanRetry);
    }

    private static HttpResponseMessage Json(string body, HttpStatusCode status = HttpStatusCode.OK) =>
        FakeExtractionService.Json(body, status);
}

/// <summary>Stands in for the Python service. Sees the text of every extraction.</summary>
public sealed class FakeExtractionService(Func<string, Task<HttpResponseMessage>> respond)
    : HttpMessageHandler
{
    private readonly List<string> _texts = [];

    public FakeExtractionService(Func<string, HttpResponseMessage> respond)
        : this(text => Task.FromResult(respond(text)))
    {
    }

    public IReadOnlyList<string> Texts
    {
        get
        {
            lock (_texts)
            {
                return [.. _texts];
            }
        }
    }

    public static HttpResponseMessage Json(string body, HttpStatusCode status = HttpStatusCode.OK) =>
        new(status) { Content = new StringContent(body, System.Text.Encoding.UTF8, "application/json") };

    public ExtractionClient CreateClient() =>
        new(new HttpClient(this, disposeHandler: false) { BaseAddress = new Uri("http://127.0.0.1:8001") });

    protected override async Task<HttpResponseMessage> SendAsync(
        HttpRequestMessage request, CancellationToken cancellationToken)
    {
        Assert.Equal("/extractions", request.RequestUri?.AbsolutePath);
        var body = await request.Content!.ReadAsStringAsync(cancellationToken);
        var text = JsonDocument.Parse(body).RootElement.GetProperty("text").GetString()!;
        lock (_texts)
        {
            _texts.Add(text);
        }

        // The real service can also be cancelled while it works.
        return await respond(text).WaitAsync(cancellationToken);
    }
}
