using System.Net;
using System.Text;
using Microsoft.AspNetCore.Mvc.Testing;
using Xunit;

namespace Countersign.Api.Tests;

/// <summary>An invalid log is rejected with its reason before the database is used.</summary>
public sealed class ReviewLogRequestTests(WebApplicationFactory<Program> factory)
    : IClassFixture<WebApplicationFactory<Program>>
{
    private const string First = "00000000-0000-0000-0000-000000000001";
    private const string Second = "00000000-0000-0000-0000-000000000002";

    private const string NoVersion = "The log has no interface version.";
    private const string InvalidTimes = "The times in the log are not valid.";
    private const string OtherDecisions = "The log does not match the decisions.";

    [Theory]
    [InlineData(NoVersion, " ", 10, $$"""{"suggestion_id":"{{First}}","decision":"accepted","active_ms":5}""")]
    [InlineData(InvalidTimes, "v1", -1, $$"""{"suggestion_id":"{{First}}","decision":"accepted","active_ms":-1}""")]
    [InlineData(InvalidTimes, "v1", 10, $$"""{"suggestion_id":"{{First}}","decision":"accepted","active_ms":-1}""")]
    [InlineData(InvalidTimes, "v1", 10, $$"""{"suggestion_id":"{{First}}","decision":"accepted","active_ms":11}""")]
    [InlineData(InvalidTimes, "v1", 10, $$"""
        {"suggestion_id":"{{First}}","decision":"rejected","active_ms":6},
        {"suggestion_id":"{{First}}","decision":"accepted","active_ms":5}
        """)]
    [InlineData(OtherDecisions, "v1", 10, "")]
    [InlineData(OtherDecisions, "v1", 10, "null")]
    [InlineData(OtherDecisions, "v1", 10, $$"""
        {"suggestion_id":"{{First}}","decision":"accepted","active_ms":5},
        {"suggestion_id":"{{First}}","decision":"rejected","active_ms":6}
        """)]
    [InlineData(OtherDecisions, "v1", 10, $$"""
        {"suggestion_id":"{{First}}","decision":"accepted","active_ms":5},
        {"suggestion_id":"{{Second}}","decision":"accepted","active_ms":6}
        """)]
    public async Task Invalid_log_is_rejected_with_its_reason(
        string reason, string version, long activeMs, string events)
    {
        using var response = await ReviewAsync($$"""
            "interface_version":"{{version}}","active_ms":{{activeMs}},
            "compact_suggestion_ids":[],"events":[{{events}}]
            """);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Contains(reason, await response.Content.ReadAsStringAsync(), StringComparison.Ordinal);
    }

    [Fact]
    public async Task Compact_suggestions_must_be_part_of_the_review()
    {
        using var response = await ReviewAsync($$"""
            "interface_version":"v1","active_ms":10,"compact_suggestion_ids":["{{Second}}"],
            "events":[{"suggestion_id":"{{First}}","decision":"accepted","active_ms":5}]
            """);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Contains(
            OtherDecisions, await response.Content.ReadAsStringAsync(), StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("")]
    [InlineData("\"compact_suggestion_ids\":null,")]
    public async Task Log_needs_the_compact_suggestions(string field)
    {
        using var response = await ReviewAsync($$"""
            "interface_version":"v1","active_ms":10,{{field}}
            "events":[{"suggestion_id":"{{First}}","decision":"accepted","active_ms":5}]
            """);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    }

    private async Task<HttpResponseMessage> ReviewAsync(string log)
    {
        using var client = factory.CreateClient();
        using var content = new StringContent(
            $$"""
            {"decisions":[{"suggestion_id":"{{First}}","decision":"accepted"}],"log":{ {{log}} } }
            """,
            Encoding.UTF8,
            "application/json");
        return await client.PostAsync(
            new Uri($"/dictations/{Guid.NewGuid()}/review", UriKind.Relative), content);
    }
}
