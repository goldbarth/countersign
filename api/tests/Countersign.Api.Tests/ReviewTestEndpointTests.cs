using System.Net;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using Countersign.Api.Dictations;
using Xunit;

namespace Countersign.Api.Tests;

/// <summary>Tests with planted errors and the data for the report (docs/messung.md).</summary>
public sealed class ReviewTestEndpointTests
{
    private const string Original = """
        {"resource_type":"Observation","name":"Fieber","presence":"absent","value":null,"unit":null}
        """;

    private const string WithError = """
        {"suggestion":{
           "entry":{"resource_type":"Observation","name":"Fieber","presence":"present",
                    "value":null,"unit":null},
           "evidence":"Kein Fieber","confidence":0.95,
           "fact_check":{"status":"supported","problems":[],"start":0,"end":11}},
         "correct":false,
         "error":{"kind":"negation","original":{"resource_type":"Observation","name":"Fieber",
                  "presence":"absent","value":null,"unit":null}}}
        """;

    private const string WithoutError = """
        {"suggestion":{
           "entry":{"resource_type":"Observation","name":"Husten","presence":"present",
                    "value":null,"unit":null},
           "evidence":"Husten","confidence":0.5,
           "fact_check":{"status":"supported","problems":[],"start":13,"end":19}},
         "correct":true,
         "error":null}
        """;

    private static readonly Uri Dictations = new("/dictations", UriKind.Relative);
    private static readonly Uri Measurements = new("/measurements", UriKind.Relative);
    private static readonly Uri ReviewTests = new("/review-tests", UriKind.Relative);

    [DatabaseFact]
    public async Task Loaded_test_can_be_reviewed_at_once_and_does_not_reveal_its_errors()
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();
        await AddNormalDictationAsync(database, reviewedAt: null);

        using var response = await LoadAsync(client, "1");

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var list = await GetAsync(client, Dictations);
        Assert.Equal(
            [true, true, false],
            list.EnumerateArray().Select(dictation => dictation.GetProperty("is_test").GetBoolean()));
        Assert.Equal(
            ["ready", "ready", "waiting"],
            list.EnumerateArray().Select(dictation => dictation.GetProperty("status").GetString()));

        // Newest first, so the first dictation of the set is at the top.
        var first = await GetAsync(client, DictationUri(list[0]));
        Assert.Equal("Kein Fieber. Husten.", first.GetProperty("text").GetString());
        Assert.Equal("some-model", first.GetProperty("model").GetString());
        Assert.True(first.GetProperty("is_test").GetBoolean());
        var suggestions = first.GetProperty("suggestions").EnumerateArray().ToList();
        Assert.Equal(
            ["Fieber", "Husten"],
            suggestions.Select(s => s.GetProperty("entry").GetProperty("name").GetString()));
        Assert.All(suggestions, suggestion => Assert.Equal(
            ["confidence", "entry", "evidence", "fact_check", "id", "review"],
            suggestion.EnumerateObject().Select(property => property.Name).Order()));
        Assert.DoesNotContain("case", first.GetRawText(), StringComparison.Ordinal);
        Assert.DoesNotContain("case", list.GetRawText(), StringComparison.Ordinal);
    }

    [DatabaseFact]
    public async Task Measured_set_can_be_loaded_only_once_but_practice_again()
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();

        using var first = await LoadAsync(client, "1");
        using var again = await LoadAsync(client, "1");
        using var other = await LoadAsync(client, "2");
        using var practice = await LoadAsync(client, "probe", practice: true);
        using var practiceAgain = await LoadAsync(client, "probe", practice: true);

        Assert.Equal(HttpStatusCode.Created, first.StatusCode);
        Assert.Equal(HttpStatusCode.Conflict, again.StatusCode);
        Assert.Contains(
            "The set was already loaded.",
            await again.Content.ReadAsStringAsync(),
            StringComparison.Ordinal);
        Assert.Equal(HttpStatusCode.Created, other.StatusCode);
        Assert.Equal(HttpStatusCode.Created, practice.StatusCode);
        Assert.Equal(HttpStatusCode.Created, practiceAgain.StatusCode);
        Assert.Equal(8, (await GetAsync(client, Dictations)).GetArrayLength());
    }

    [DatabaseTheory]
    [InlineData("""{"name":"","practice":false,"model":"m","dictations":[$1]}""")]
    [InlineData("""{"name":"1","practice":false,"model":"m","dictations":[]}""")]
    [InlineData("""{"name":"1","practice":false,"model":"m","dictations":[null]}""")]
    [InlineData("""
        {"name":"1","practice":false,"model":"m",
         "dictations":[{"case_id":"a","text":"Husten.","suggestions":[null]}]}
        """)]
    public async Task Invalid_set_is_a_bad_request_and_stores_nothing(string body)
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();
        var valid = """{"case_id":"a","text":"Husten.","suggestions":[]}""";

        using var response = await PostAsync(
            client, ReviewTests, body.Replace("$1", valid, StringComparison.Ordinal));

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Equal(0, (await GetAsync(client, Dictations)).GetArrayLength());
    }

    [DatabaseFact]
    public async Task Solution_stays_secret_until_the_whole_test_is_reviewed()
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();
        using var loaded = await LoadAsync(client, "1");
        var testId = (await loaded.Content.ReadFromJsonAsync<JsonElement>()).GetProperty("id").GetGuid();
        var list = await GetAsync(client, Dictations);

        await ReviewAsync(client, list[0]);
        var during = await GetAsync(client, Measurements);
        Assert.Equal(0, during.GetProperty("tests").GetArrayLength());
        Assert.Equal(0, during.GetProperty("dictations").GetArrayLength());

        await ReviewAsync(client, list[1]);
        var after = await GetAsync(client, Measurements);
        var test = Assert.Single(after.GetProperty("tests").EnumerateArray().ToList());
        Assert.Equal(testId, test.GetProperty("id").GetGuid());
        Assert.Equal("1", test.GetProperty("name").GetString());
        Assert.False(test.GetProperty("practice").GetBoolean());

        var dictations = after.GetProperty("dictations").EnumerateArray().ToList();
        Assert.Equal(
            ["case-a", "case-b"],
            dictations.Select(dictation => dictation.GetProperty("case_id").GetString()).Order());
        Assert.All(
            dictations,
            dictation => Assert.Equal(testId, dictation.GetProperty("review_test_id").GetGuid()));
        var first = dictations.Single(d => d.GetProperty("case_id").GetString() == "case-a");
        Assert.Equal(1500, first.GetProperty("log").GetProperty("active_ms").GetInt64());
        Assert.Equal("v1", first.GetProperty("log").GetProperty("interface_version").GetString());
        Assert.Equal(2, first.GetProperty("log").GetProperty("events").GetArrayLength());

        var suggestions = first.GetProperty("suggestions").EnumerateArray().ToList();
        Assert.Equal(
            suggestions[0].GetProperty("id").GetGuid(),
            Assert.Single(first.GetProperty("log").GetProperty("compact_suggestion_ids")
                .EnumerateArray().ToList()).GetGuid());
        Assert.All(suggestions, suggestion => Assert.Equal(
            "accepted", suggestion.GetProperty("review").GetProperty("decision").GetString()));
        var solution = suggestions[0].GetProperty("solution");
        Assert.False(solution.GetProperty("correct").GetBoolean());
        Assert.Equal("negation", solution.GetProperty("error").GetProperty("kind").GetString());
        Assert.True(JsonElement.DeepEquals(
            JsonDocument.Parse(Original).RootElement,
            solution.GetProperty("error").GetProperty("original")));
        var other = suggestions[1].GetProperty("solution");
        Assert.True(other.GetProperty("correct").GetBoolean());
        Assert.Equal(JsonValueKind.Null, other.GetProperty("error").ValueKind);
    }

    [DatabaseFact]
    public async Task Test_dictation_cannot_be_reviewed_without_a_log()
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();
        using var loaded = await LoadAsync(client, "1");
        var list = await GetAsync(client, Dictations);
        var uri = DictationUri(list[1]);

        using var response = await PostAsync(
            client, new Uri($"{uri}/review", UriKind.Relative), """{"decisions":[]}""");

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Contains(
            "A review test needs a log.",
            await response.Content.ReadAsStringAsync(),
            StringComparison.Ordinal);
        Assert.Equal(
            JsonValueKind.Null, (await GetAsync(client, uri)).GetProperty("reviewed_at").ValueKind);
        // The review is not lost: it can still be saved with a log.
        await ReviewAsync(client, list[1]);
    }

    [DatabaseFact]
    public async Task Measurements_include_reviewed_normal_dictations_with_their_waiting_time()
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();
        await AddNormalDictationAsync(database, reviewedAt: null);
        var reviewed = await AddNormalDictationAsync(database, DateTimeOffset.UtcNow);

        var measurements = await GetAsync(client, Measurements);

        var dictation = Assert.Single(
            measurements.GetProperty("dictations").EnumerateArray().ToList());
        Assert.Equal(reviewed.Id, dictation.GetProperty("id").GetGuid());
        Assert.Equal(JsonValueKind.Null, dictation.GetProperty("review_test_id").ValueKind);
        // Reviewed before there were logs.
        Assert.Equal(JsonValueKind.Null, dictation.GetProperty("log").ValueKind);
        Assert.Equal(
            TimeSpan.FromSeconds(2),
            dictation.GetProperty("extraction_started_at").GetDateTimeOffset()
            - dictation.GetProperty("created_at").GetDateTimeOffset());
        Assert.Equal(
            TimeSpan.FromSeconds(30),
            dictation.GetProperty("extraction_finished_at").GetDateTimeOffset()
            - dictation.GetProperty("extraction_started_at").GetDateTimeOffset());
    }

    private static async Task<Dictation> AddNormalDictationAsync(
        TestDatabase database, DateTimeOffset? reviewedAt)
    {
        // Whole seconds, because PostgreSQL does not store the last digit.
        var created = DateTimeOffset.FromUnixTimeSeconds(1_790_000_000);
        var dictation = new Dictation
        {
            Text = "Husten.",
            CreatedAt = created,
            Status = reviewedAt is null ? DictationStatus.Waiting : DictationStatus.Ready,
            ExtractionStartedAt = reviewedAt is null ? null : created.AddSeconds(2),
            ExtractionFinishedAt = reviewedAt is null ? null : created.AddSeconds(32),
            ReviewedAt = reviewedAt,
        };
        await database.ChangeAsync(context =>
        {
            context.Add(dictation);
            return context.SaveChangesAsync();
        });
        return dictation;
    }

    private static Task<HttpResponseMessage> LoadAsync(
        HttpClient client, string name, bool practice = false) =>
        PostAsync(client, ReviewTests, $$"""
            {"name":"{{name}}","practice":{{(practice ? "true" : "false")}},"model":"some-model",
             "dictations":[
               {"case_id":"case-a","text":"Kein Fieber. Husten.",
                "suggestions":[{{WithError}},{{WithoutError}}]},
               {"case_id":"case-b","text":"Unauffällig.","suggestions":[]}]}
            """);

    private static async Task ReviewAsync(HttpClient client, JsonElement summary)
    {
        var uri = DictationUri(summary);
        var ids = (await GetAsync(client, uri)).GetProperty("suggestions").EnumerateArray()
            .Select(suggestion => suggestion.GetProperty("id").GetGuid())
            .ToList();
        var decisions = ids.Select(id => $$"""{"suggestion_id":"{{id}}","decision":"accepted"}""");
        var events = ids.Select(id =>
            $$"""{"suggestion_id":"{{id}}","decision":"accepted","active_ms":1000}""");

        using var response = await PostAsync(
            client,
            new Uri($"{uri}/review", UriKind.Relative),
            $$"""
            {"decisions":[{{string.Join(',', decisions)}}],
             "log":{"interface_version":"v1","active_ms":1500,
                    "compact_suggestion_ids":[{{string.Join(',', ids.Take(1).Select(id => $"\"{id}\""))}}],
                    "events":[{{string.Join(',', events)}}]} }
            """);
        Assert.Equal(HttpStatusCode.NoContent, response.StatusCode);
    }

    private static Uri DictationUri(JsonElement summary) =>
        new($"/dictations/{summary.GetProperty("id").GetGuid()}", UriKind.Relative);

    private static Task<JsonElement> GetAsync(HttpClient client, Uri uri) =>
        client.GetFromJsonAsync<JsonElement>(uri);

    private static async Task<HttpResponseMessage> PostAsync(HttpClient client, Uri uri, string body)
    {
        using var content = new StringContent(body, Encoding.UTF8, "application/json");
        return await client.PostAsync(uri, content);
    }
}
