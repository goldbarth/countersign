using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using Xunit;

namespace Countersign.Api.Tests;

public sealed class DictationEndpointTests
{
    private static readonly Uri Dictations = new("/dictations", UriKind.Relative);

    [DatabaseFact]
    public async Task Post_stores_the_dictation_as_waiting_and_answers_at_once()
    {
        await using var database = await TestDatabase.CreateAsync();
        using var client = database.CreateClient();

        using var response = await client.PostAsJsonAsync(Dictations, new { text = "Kein Fieber." });

        Assert.Equal(HttpStatusCode.Accepted, response.StatusCode);
        var created = await response.Content.ReadFromJsonAsync<JsonElement>();
        Assert.Equal("waiting", created.GetProperty("status").GetString());
        var id = created.GetProperty("id").GetGuid();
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

        Assert.Equal(id, dictation.GetProperty("id").GetGuid());
        Assert.Equal(text, dictation.GetProperty("text").GetString());
        Assert.Equal("waiting", dictation.GetProperty("status").GetString());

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
        Assert.Equal([second, first], list.Select(dictation => dictation.GetProperty("id").GetGuid()));
        Assert.All(list, dictation =>
        {
            Assert.Equal("waiting", dictation.GetProperty("status").GetString());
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
        return created.GetProperty("id").GetGuid();
    }
}
