using System.Net;
using Countersign.Api.Extraction;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Xunit;

namespace Countersign.Api.Tests;

public sealed class LoadModelEndpointTests(WebApplicationFactory<Program> factory)
    : IClassFixture<WebApplicationFactory<Program>>
{
    [Fact]
    public async Task Post_asks_the_extraction_service_to_load_the_model()
    {
        using var service = new FakeService(() => new HttpResponseMessage(HttpStatusCode.NoContent));

        using var response = await PostAsync(service);

        Assert.Equal(HttpStatusCode.NoContent, response.StatusCode);
        Assert.Equal(["POST http://127.0.0.1:8001/model/load"], service.Requests);
    }

    [Fact]
    public async Task Post_reports_the_reason_of_the_extraction_service()
    {
        using var service = new FakeService(() => new HttpResponseMessage(HttpStatusCode.BadGateway)
        {
            Content = new StringContent("""{"detail":"Ollama answered 404: model not found"}"""),
        });

        using var response = await PostAsync(service);

        Assert.Equal(HttpStatusCode.ServiceUnavailable, response.StatusCode);
        Assert.Contains(
            "Ollama answered 404: model not found",
            await response.Content.ReadAsStringAsync(),
            StringComparison.Ordinal);
    }

    [Fact]
    public async Task Post_reports_that_the_extraction_service_is_not_running()
    {
        using var service = new FakeService(() => throw new HttpRequestException("connection refused"));

        using var response = await PostAsync(service);

        Assert.Equal(HttpStatusCode.ServiceUnavailable, response.StatusCode);
        Assert.Contains(
            "connection refused",
            await response.Content.ReadAsStringAsync(),
            StringComparison.Ordinal);
    }

    private async Task<HttpResponseMessage> PostAsync(FakeService service)
    {
        using var app = factory.WithWebHostBuilder(host => host.ConfigureTestServices(services =>
            services.AddHttpClient<ExtractionClient>().ConfigurePrimaryHttpMessageHandler(() => service)));
        using var client = app.CreateClient();
        return await client.PostAsync(new Uri("/model/load", UriKind.Relative), content: null);
    }

    private sealed class FakeService(Func<HttpResponseMessage> respond) : HttpMessageHandler
    {
        public List<string> Requests { get; } = [];

        protected override Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request, CancellationToken cancellationToken)
        {
            Requests.Add($"{request.Method} {request.RequestUri}");
            return Task.FromResult(respond());
        }
    }
}
