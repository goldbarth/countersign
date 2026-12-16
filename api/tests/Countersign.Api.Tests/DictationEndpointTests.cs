using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using Countersign.Api.Dictations;
using Countersign.Api.Suggestions;
using Xunit;

namespace Countersign.Api.Tests;

public sealed class DictationEndpointTests
{
    private static readonly Uri Dictations = new("/dictations", UriKind.Relative);

    [DatabaseFact]
    public async Task List_returns_short_and_truncated_previews_with_null_counts_while_waiting()
    {
        const string shortText = "Kein Fieber.";
        var longText = string.Concat(Enumerable.Repeat("Der Husten besteht weiterhin. ", 6));

        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();
        var shortId = await CreateAsync(client, shortText);
        var longId = await CreateAsync(client, longText);

        var list = await client.GetFromJsonAsync<JsonElement[]>(Dictations);

        Assert.NotNull(list);
        var byId = list.ToDictionary(item => item.GetProperty("id")
            .GetGuid());
        Assert.Equal(shortText, byId[shortId]
            .GetProperty("text_preview")
            .GetString());
        Assert.Equal(longText[..160], byId[longId]
            .GetProperty("text_preview")
            .GetString());
        Assert.All(list, item =>
        {
            Assert.Equal(JsonValueKind.Null, item.GetProperty("suggestion_count")
                .ValueKind);
            Assert.Equal(JsonValueKind.Null, item.GetProperty("close_review_count")
                .ValueKind);
        });
    }

    [DatabaseFact]
    public async Task List_counts_all_suggestions_and_those_needing_close_review_when_ready()
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();
        var dictation = new Dictation
        {
            Text = "Husten.",
            Status = DictationStatus.Ready,
            CreatedAt = DateTimeOffset.UtcNow,
        };
        (FactCheckStatus Status, double Confidence)[] cases =
        [
            (FactCheckStatus.Unsupported, 0.99),
            (FactCheckStatus.Supported, 0.89),
            (FactCheckStatus.Supported, 0.90),
        ];

        for (var position = 0; position < cases.Length; position++)
        {
            var (status, confidence) = cases[position];
            dictation.Suggestions.Add(new Suggestion
            {
                Position = position,
                Entry = new Observation
                {
                    Name = "Husten",
                    Presence = Presence.Present,
                    Value = null,
                    Unit = null
                },
                Evidence = "Husten",
                Confidence = confidence,
                FactCheck = new FactCheck(status, [], 0, 6),
            });
        }

        await database.ChangeAsync(context =>
        {
            context.Add(dictation);
            return context.SaveChangesAsync();
        });

        var list = await client.GetFromJsonAsync<JsonElement[]>(Dictations);

        Assert.NotNull(list);
        var item = Assert.Single(list);
        Assert.Equal(3, item.GetProperty("suggestion_count")
            .GetInt32());
        Assert.Equal(2, item.GetProperty("close_review_count")
            .GetInt32());
    }

    [DatabaseFact]
    public async Task Post_stores_the_dictation_as_waiting_and_answers_at_once()
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();

        using var response = await client.PostAsJsonAsync(Dictations, new { text = "Kein Fieber." });

        Assert.Equal(HttpStatusCode.Accepted, response.StatusCode);
        var created = await response.Content.ReadFromJsonAsync<JsonElement>();
        Assert.Equal("waiting", created.GetProperty("status")
            .GetString());
        var id = created.GetProperty("id")
            .GetGuid();
        Assert.Equal($"/dictations/{id}", response.Headers.Location?.ToString());
    }

    [DatabaseFact]
    public async Task Get_returns_the_text_unchanged_while_the_dictation_is_waiting()
    {
        // Trimming or normalising the text would move the positions of the evidence.
        const string text = "  Größe 164 cm.\r\n\tKein Fieber 🌡. ";
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();

        var id = await CreateAsync(client, text);
        var dictation = await client.GetFromJsonAsync<JsonElement>(
            new Uri($"/dictations/{id}", UriKind.Relative));

        Assert.Equal(id, dictation.GetProperty("id")
            .GetGuid());
        Assert.Equal(text, dictation.GetProperty("text")
            .GetString());
        Assert.Equal("waiting", dictation.GetProperty("status")
            .GetString());

        using var unknown = await client.GetAsync(
            new Uri($"/dictations/{Guid.NewGuid()}", UriKind.Relative));
        Assert.Equal(HttpStatusCode.NotFound, unknown.StatusCode);
    }

    [DatabaseFact]
    public async Task List_shows_the_newest_dictation_first_with_its_status_but_without_the_text()
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();
        var first = await CreateAsync(client, "Erstes Diktat.");
        var second = await CreateAsync(client, "Zweites Diktat.");

        var list = await client.GetFromJsonAsync<JsonElement[]>(Dictations);

        Assert.NotNull(list);
        Assert.Equal([second, first], list.Select(dictation => dictation.GetProperty("id")
            .GetGuid()));
        Assert.All(list, dictation =>
        {
            Assert.Equal("waiting", dictation.GetProperty("status")
                .GetString());
            Assert.False(dictation.TryGetProperty("text", out _));
        });
    }

    [DatabaseTheory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("  \r\n\t")]
    public async Task Post_rejects_an_empty_dictation_and_stores_nothing(string? text)
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();

        using var response = await client.PostAsJsonAsync(Dictations, new { text });

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Contains(
            "The dictation is empty.",
            await response.Content.ReadAsStringAsync(),
            StringComparison.Ordinal);
        Assert.Empty((await client.GetFromJsonAsync<JsonElement[]>(Dictations))!);
    }

    private static async Task<Guid> CreateAsync(HttpClient client, string text)
    {
        using var response = await client.PostAsJsonAsync(Dictations, new { text });
        Assert.Equal(HttpStatusCode.Accepted, response.StatusCode);
        var created = await response.Content.ReadFromJsonAsync<JsonElement>();
        return created.GetProperty("id")
            .GetGuid();
    }
}
