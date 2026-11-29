using System.Net;
using System.Text;
using Microsoft.AspNetCore.Mvc.Testing;
using Xunit;

namespace Countersign.Api.Tests;

/// <summary>Invalid requests are rejected before the database is used.</summary>
public sealed class ReviewRequestTests(WebApplicationFactory<Program> factory)
    : IClassFixture<WebApplicationFactory<Program>>
{
    [Theory]
    [InlineData("no json")]
    [InlineData("""{"decisions":null}""")]
    [InlineData("""{"decisions":[null]}""")]
    [InlineData("""
        {"decisions":[{"suggestion_id":"00000000-0000-0000-0000-000000000001",
                       "decision":"changed","entry":{"name":"an entry without a type"}}]}
        """)]
    public async Task Invalid_review_is_a_bad_request_and_not_a_server_error(string body)
    {
        using var client = factory.CreateClient();
        using var content = new StringContent(body, Encoding.UTF8, "application/json");

        using var response = await client.PostAsync(
            new Uri($"/dictations/{Guid.NewGuid()}/review", UriKind.Relative), content);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    }
}
