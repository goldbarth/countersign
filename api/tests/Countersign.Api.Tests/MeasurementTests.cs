using System.Diagnostics;
using System.Net;
using System.Text;
using Countersign.Api.Dictations;
using Countersign.Api.Reviews;
using Countersign.Api.Suggestions;
using Microsoft.EntityFrameworkCore;
using Xunit;

namespace Countersign.Api.Tests;

/// <summary>What is stored for the measurement (docs/messung.md).</summary>
public sealed class MeasurementTests
{
    private const string Empty = """{"model":"some-model","suggestions":[]}""";

    [DatabaseFact]
    public async Task Log_is_stored_with_the_review_and_stays_if_a_second_review_is_rejected()
    {
        await using var database = await TestDatabase.CreateAsync();
        var dictation = NewDictation(DictationStatus.Ready);
        var suggestion = new Suggestion
        {
            Position = 0,
            Entry = new Observation
            {
                Name = "Husten",
                Presence = Presence.Present,
                Value = null,
                Unit = null,
            },
            Evidence = "Husten",
            Confidence = 0.5,
            FactCheck = new FactCheck(FactCheckStatus.Supported, [], 0, 6),
        };
        dictation.Suggestions.Add(suggestion);
        await AddAsync(database, dictation);
        using var client = database.CreateClient();

        using var first = await ReviewAsync(client, dictation.Id, $$"""
            {"decisions":[{"suggestion_id":"{{suggestion.Id}}","decision":"rejected"}],
             "log":{"interface_version":"v1","active_ms":2500,
                    "compact_suggestion_ids":["{{suggestion.Id}}"],"events":[
               {"suggestion_id":"{{suggestion.Id}}","decision":"accepted","active_ms":1000},
               {"suggestion_id":"{{suggestion.Id}}","decision":"rejected","active_ms":2500}
             ]} }
            """);
        using var second = await ReviewAsync(client, dictation.Id, $$"""
            {"decisions":[{"suggestion_id":"{{suggestion.Id}}","decision":"accepted"}],
             "log":{"interface_version":"v2","active_ms":1,
                    "compact_suggestion_ids":[],"events":[
               {"suggestion_id":"{{suggestion.Id}}","decision":"accepted","active_ms":1}
             ]} }
            """);

        Assert.Equal(HttpStatusCode.NoContent, first.StatusCode);
        Assert.Equal(HttpStatusCode.Conflict, second.StatusCode);
        var log = Assert.Single(await LogsAsync(database));
        Assert.Equal(dictation.Id, log.DictationId);
        Assert.Equal("v1", log.InterfaceVersion);
        Assert.Equal(2500, log.ActiveMs);
        Assert.NotNull(log.CompactSuggestionIds);
        Assert.Equal([suggestion.Id], log.CompactSuggestionIds);
        Assert.Equal(
            [
                new ReviewEvent(suggestion.Id, ReviewDecision.Accepted, 1000),
                new ReviewEvent(suggestion.Id, ReviewDecision.Rejected, 2500),
            ],
            log.Events);
    }

    [DatabaseFact]
    public async Task Empty_review_can_have_a_log()
    {
        await using var database = await TestDatabase.CreateAsync();
        var dictation = NewDictation(DictationStatus.Ready);
        await AddAsync(database, dictation);
        using var client = database.CreateClient();

        using var response = await ReviewAsync(client, dictation.Id, """
            {"decisions":[],"log":{"interface_version":"v1","active_ms":0,
             "compact_suggestion_ids":[],"events":[]}}
            """);

        Assert.Equal(HttpStatusCode.NoContent, response.StatusCode);
        Assert.Empty(Assert.Single(await LogsAsync(database)).Events);
    }

    [DatabaseTheory]
    [InlineData(Empty, HttpStatusCode.OK, DictationStatus.Ready)]
    [InlineData("""{"detail":"broken"}""", HttpStatusCode.BadGateway, DictationStatus.Failed)]
    public async Task Extraction_stores_when_it_started_and_finished(
        string body, HttpStatusCode status, DictationStatus expected)
    {
        var answer = new TaskCompletionSource<HttpResponseMessage>();
        using var service = new FakeExtractionService(_ => answer.Task);
        await using var database = await TestDatabase.CreateAsync(service);
        var dictation = NewDictation(DictationStatus.Waiting);
        await AddAsync(database, dictation);
        using var client = database.CreateClient();

        var running = await WaitForAsync(database, dictation.Id, DictationStatus.Running);
        Assert.NotNull(running.ExtractionStartedAt);
        Assert.Null(running.ExtractionFinishedAt);

        answer.SetResult(FakeExtractionService.Json(body, status));
        var finished = await WaitForAsync(database, dictation.Id, expected);
        Assert.Equal(running.ExtractionStartedAt, finished.ExtractionStartedAt);
        Assert.True(finished.CreatedAt <= finished.ExtractionStartedAt);
        Assert.True(finished.ExtractionStartedAt <= finished.ExtractionFinishedAt);
    }

    [DatabaseFact]
    public async Task Only_the_last_attempt_counts_as_extraction()
    {
        var secondCall = DateTimeOffset.MaxValue;
        var calls = 0;
        using var service = new FakeExtractionService(async _ =>
        {
            if (Interlocked.Increment(ref calls) == 1)
            {
                await Task.Delay(100);
                return FakeExtractionService.Json(
                    """{"detail":"Ollama is not reachable"}""", HttpStatusCode.ServiceUnavailable);
            }

            secondCall = DateTimeOffset.UtcNow;
            return FakeExtractionService.Json(Empty);
        });
        await using var database = await TestDatabase.CreateAsync(service);
        var dictation = NewDictation(DictationStatus.Waiting);
        await AddAsync(database, dictation);
        using var client = database.CreateClient();

        var ready = await WaitForAsync(database, dictation.Id, DictationStatus.Ready);

        Assert.Equal(2, calls);
        Assert.NotNull(ready.ExtractionStartedAt);
        // The first attempt alone took 100 ms and is part of the waiting time.
        Assert.True(ready.ExtractionStartedAt - ready.CreatedAt >= TimeSpan.FromMilliseconds(100));
        Assert.True(ready.ExtractionStartedAt <= secondCall);
    }

    private static Dictation NewDictation(DictationStatus status) =>
        new() { Text = "Husten.", Status = status, CreatedAt = DateTimeOffset.UtcNow };

    private static Task AddAsync(TestDatabase database, Dictation dictation) =>
        database.ChangeAsync(context =>
        {
            context.Add(dictation);
            return context.SaveChangesAsync();
        });

    private static async Task<List<ReviewLog>> LogsAsync(TestDatabase database)
    {
        List<ReviewLog> logs = [];
        await database.ChangeAsync(async context => logs = await context.ReviewLogs.ToListAsync());
        return logs;
    }

    private static async Task<HttpResponseMessage> ReviewAsync(HttpClient client, Guid id, string body)
    {
        using var content = new StringContent(body, Encoding.UTF8, "application/json");
        return await client.PostAsync(new Uri($"/dictations/{id}/review", UriKind.Relative), content);
    }

    private static async Task<Dictation> WaitForAsync(
        TestDatabase database, Guid id, DictationStatus expected)
    {
        Dictation? dictation = null;
        for (var waited = Stopwatch.StartNew(); waited.Elapsed < TimeSpan.FromSeconds(5);)
        {
            await database.ChangeAsync(async context =>
                dictation = await context.Dictations.SingleAsync(d => d.Id == id));
            if (dictation!.Status == expected)
            {
                return dictation;
            }

            await Task.Delay(20);
        }

        Assert.Fail($"The dictation should be {expected}, but it is still {dictation?.Status}.");
        return dictation!;
    }
}
