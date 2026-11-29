using System.Text.Json;
using Countersign.Api.Data;
using Countersign.Api.Extraction;
using FastEndpoints;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddFastEndpoints();
builder.Services.AddDbContext<AppDbContext>((services, options) => options.UseNpgsql(
    services.GetRequiredService<IConfiguration>().GetConnectionString("Database")
    ?? throw new InvalidOperationException("ConnectionStrings:Database is missing.")));
builder.Services.AddHttpClient<ExtractionClient>((services, http) =>
{
    var baseUrl = services.GetRequiredService<IConfiguration>().GetValue<Uri>("Extraction:BaseUrl");
    http.BaseAddress = baseUrl ?? throw new InvalidOperationException("Extraction:BaseUrl is missing.");
    http.Timeout = ExtractionClient.Timeout;
});
builder.Services.AddOptions<ExtractionQueueOptions>().BindConfiguration("ExtractionQueue");
builder.Services.AddHostedService<ExtractionWorker>();

var app = builder.Build();
app.UseFastEndpoints(config =>
{
    AppJson.Configure(config.Serializer.Options);
    config.Serializer.RequestDeserializer = async (request, type, _, ct) =>
    {
        try
        {
            return await request.ReadFromJsonAsync(type, AppJson.Options, ct);
        }
        catch (NotSupportedException error)
        {
            // An entry without a type. As a JsonException, it becomes a 400 instead of a 500.
            throw new JsonException(error.Message, error);
        }
    };
});
app.Run();

public partial class Program;
