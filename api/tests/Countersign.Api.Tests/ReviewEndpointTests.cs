using System.Diagnostics;
using System.Net;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using Countersign.Api.Dictations;
using Countersign.Api.Suggestions;
using Xunit;

namespace Countersign.Api.Tests;

public sealed class ReviewEndpointTests
{
    private const string Corrected = """
        {"resource_type":"Condition","name":"Asthma","verification_status":"provisional",
         "clinical_status":"active"}
        """;

    [DatabaseFact]
    public async Task Dictation_is_extracted_reviewed_and_keeps_its_original_suggestions()
    {
        using var service = new FakeExtractionService(_ => FakeExtractionService.Json("""
            {"model":"some-model","suggestions":[
              {"entry":{"resource_type":"Observation","name":"Fieber","presence":"absent",
                        "value":null,"unit":null},
               "evidence":"Kein Fieber","confidence":0.9,
               "fact_check":{"status":"supported","problems":[],"start":0,"end":11}},
              {"entry":{"resource_type":"Condition","name":"Asthma",
                        "verification_status":"confirmed","clinical_status":"active"},
               "evidence":"V. a. Asthma","confidence":0.4,
               "fact_check":{"status":"supported","problems":[],"start":13,"end":25}},
              {"entry":{"resource_type":"Observation","name":"Husten","presence":"present",
                        "value":null,"unit":null},
               "evidence":"Husten","confidence":0.3,
               "fact_check":{"status":"unsupported","problems":["evidence_not_found"],
                             "start":null,"end":null}}]}
            """));
        await using var database = await TestDatabase.CreateAsync(service);
        using var client = database.CreateClient();
        using var created = await client.PostAsJsonAsync(
            new Uri("/dictations", UriKind.Relative), new { text = "Kein Fieber. V. a. Asthma." });
        var id = (await created.Content.ReadFromJsonAsync<JsonElement>()).GetProperty("id").GetGuid();
        var ready = await GetAsync(client, id);
        for (var waited = Stopwatch.StartNew();
            ready.GetProperty("status").GetString() != "ready" && waited.Elapsed < TimeSpan.FromSeconds(5);)
        {
            await Task.Delay(20);
            ready = await GetAsync(client, id);
        }

        var ids = ready.GetProperty("suggestions").EnumerateArray()
            .Select(suggestion => suggestion.GetProperty("id").GetGuid())
            .ToList();
        // In another order than the suggestions, because the reviewer sees them sorted.
        using var response = await ReviewAsync(client, id, $$"""
            {"decisions":[
              {"suggestion_id":"{{ids[2]}}","decision":"rejected"},
              {"suggestion_id":"{{ids[1]}}","decision":"changed","entry":{{Corrected}}},
              {"suggestion_id":"{{ids[0]}}","decision":"accepted","entry":null}]}
            """);

        Assert.Equal(HttpStatusCode.NoContent, response.StatusCode);
        var reviewed = await GetAsync(client, id);
        Assert.Equal(JsonValueKind.String, reviewed.GetProperty("reviewed_at").ValueKind);
        var suggestions = reviewed.GetProperty("suggestions").EnumerateArray().ToList();
        Assert.Equal(
            ["accepted", "changed", "rejected"],
            suggestions.Select(suggestion =>
                suggestion.GetProperty("review").GetProperty("decision").GetString()));
        Assert.True(JsonElement.DeepEquals(
            JsonDocument.Parse(Corrected).RootElement,
            suggestions[1].GetProperty("review").GetProperty("entry")));
        Assert.Equal(
            "confirmed",
            suggestions[1].GetProperty("entry").GetProperty("verification_status").GetString());
    }

    [DatabaseTheory]
    [InlineData("a suggestion is missing", """[{"suggestion_id":"$1","decision":"accepted"}]""")]
    [InlineData("a suggestion appears twice", """
        [{"suggestion_id":"$1","decision":"accepted"},{"suggestion_id":"$1","decision":"rejected"},
         {"suggestion_id":"$2","decision":"accepted"}]
        """)]
    [InlineData("a suggestion is unknown", """
        [{"suggestion_id":"$1","decision":"accepted"},{"suggestion_id":"$2","decision":"accepted"},
         {"suggestion_id":"00000000-0000-0000-0000-000000000001","decision":"accepted"}]
        """)]
    [InlineData("a change has no entry", """
        [{"suggestion_id":"$1","decision":"accepted"},{"suggestion_id":"$2","decision":"changed"}]
        """)]
    [InlineData("a rejection has an entry", """
        [{"suggestion_id":"$1","decision":"accepted"},
         {"suggestion_id":"$2","decision":"rejected","entry":
          {"resource_type":"Observation","name":"Husten","presence":"absent","value":null,"unit":null}}]
        """)]
    [InlineData("a changed entry has no name", """
        [{"suggestion_id":"$1","decision":"accepted"},
         {"suggestion_id":"$2","decision":"changed","entry":
          {"resource_type":"Observation","name":" ","presence":"absent","value":null,"unit":null}}]
        """)]
    [InlineData("a changed entry has an invalid value", """
        [{"suggestion_id":"$1","decision":"accepted"},
         {"suggestion_id":"$2","decision":"changed","entry":
          {"resource_type":"Observation","name":"Husten","presence":"maybe","value":null,"unit":null}}]
        """)]
    public async Task Review_is_rejected_and_nothing_is_stored_if(string reason, string decisions)
    {
        await using var database = await TestDatabase.CreateAsync();
        var dictation = await AddAsync(database, DictationStatus.Ready, suggestions: 2);
        using var client = database.CreateClient();
        var body = decisions
            .Replace("$1", dictation.Suggestions[0].Id.ToString(), StringComparison.Ordinal)
            .Replace("$2", dictation.Suggestions[1].Id.ToString(), StringComparison.Ordinal);

        using var response = await ReviewAsync(client, dictation.Id, $$"""{"decisions":{{body}}}""");

        Assert.True(
            response.StatusCode == HttpStatusCode.BadRequest,
            $"{reason}: expected BadRequest, but was {response.StatusCode}");
        var stored = await GetAsync(client, dictation.Id);
        Assert.Equal(JsonValueKind.Null, stored.GetProperty("reviewed_at").ValueKind);
        Assert.All(
            stored.GetProperty("suggestions").EnumerateArray(),
            suggestion => Assert.Equal(JsonValueKind.Null, suggestion.GetProperty("review").ValueKind));
    }

    [DatabaseFact]
    public async Task Only_the_first_review_counts_even_if_two_arrive_at_the_same_time()
    {
        await using var database = await TestDatabase.CreateAsync();
        var dictation = await AddAsync(database, DictationStatus.Ready, suggestions: 1);
        using var client = database.CreateClient();
        string[] decisions = ["accepted", "rejected"];

        var responses = await Task.WhenAll(decisions.Select(decision =>
            ReviewAsync(client, dictation.Id, Body(dictation, decision))));

        Assert.Equal(
            [HttpStatusCode.NoContent, HttpStatusCode.Conflict],
            responses.Select(response => response.StatusCode).Order());
        var winner = decisions[Array.FindIndex(
            responses, response => response.StatusCode == HttpStatusCode.NoContent)];
        using var third = await ReviewAsync(client, dictation.Id, Body(dictation, "rejected"));
        Assert.Equal(HttpStatusCode.Conflict, third.StatusCode);
        var stored = await GetAsync(client, dictation.Id);
        Assert.Equal(
            winner,
            stored.GetProperty("suggestions")[0].GetProperty("review").GetProperty("decision").GetString());
    }

    [DatabaseFact]
    public async Task Only_a_ready_dictation_can_be_reviewed()
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();
        foreach (var status in new[]
            { DictationStatus.Waiting, DictationStatus.Running, DictationStatus.Failed })
        {
            var dictation = await AddAsync(database, status, suggestions: 0);
            using var response = await ReviewAsync(client, dictation.Id, """{"decisions":[]}""");
            Assert.Equal(HttpStatusCode.Conflict, response.StatusCode);
        }

        using var unknown = await ReviewAsync(client, Guid.NewGuid(), """{"decisions":[]}""");
        Assert.Equal(HttpStatusCode.NotFound, unknown.StatusCode);
    }

    [DatabaseFact]
    public async Task Dictation_without_suggestions_can_be_reviewed_and_the_list_shows_it()
    {
        await using var database = await TestDatabase.CreateAsync();
        var dictation = await AddAsync(database, DictationStatus.Ready, suggestions: 0);
        using var client = database.CreateClient();

        using var response = await ReviewAsync(client, dictation.Id, """{"decisions":[]}""");

        Assert.Equal(HttpStatusCode.NoContent, response.StatusCode);
        var list = await client.GetFromJsonAsync<JsonElement[]>(new Uri("/dictations", UriKind.Relative));
        Assert.Equal(JsonValueKind.String, Assert.Single(list!).GetProperty("reviewed_at").ValueKind);
    }

    private static string Body(Dictation dictation, string decision) => $$"""
        {"decisions":[{"suggestion_id":"{{dictation.Suggestions[0].Id}}","decision":"{{decision}}"}]}
        """;

    private static async Task<Dictation> AddAsync(
        TestDatabase database, DictationStatus status, int suggestions)
    {
        var dictation = new Dictation
        {
            Text = "Husten.",
            Status = status,
            CreatedAt = DateTimeOffset.UtcNow,
        };
        for (var position = 0; position < suggestions; position++)
        {
            dictation.Suggestions.Add(new Suggestion
            {
                Position = position,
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
            });
        }

        await database.ChangeAsync(context =>
        {
            context.Add(dictation);
            return context.SaveChangesAsync();
        });
        return dictation;
    }

    private static async Task<HttpResponseMessage> ReviewAsync(HttpClient client, Guid id, string body)
    {
        using var content = new StringContent(body, Encoding.UTF8, "application/json");
        return await client.PostAsync(new Uri($"/dictations/{id}/review", UriKind.Relative), content);
    }

    private static Task<JsonElement> GetAsync(HttpClient client, Guid id) =>
        client.GetFromJsonAsync<JsonElement>(new Uri($"/dictations/{id}", UriKind.Relative));
}
