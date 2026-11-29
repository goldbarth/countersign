using System.Text.Json;
using System.Text.Json.Serialization;

namespace Countersign.Api.Data;

/// <summary>One JSON format for the API, the extraction service and the database.</summary>
public static class AppJson
{
    public static JsonSerializerOptions Options { get; } = Create();

    public static void Configure(JsonSerializerOptions options)
    {
        options.PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower;
        options.Converters.Add(
            new JsonStringEnumConverter(JsonNamingPolicy.SnakeCaseLower, allowIntegerValues: false));
        // PostgreSQL sorts the keys of jsonb, so the type is not always the first one.
        options.AllowOutOfOrderMetadataProperties = true;
        // An unknown field or an unexpected null is an error and must not get lost silently.
        options.UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow;
        options.RespectNullableAnnotations = true;
        options.RespectRequiredConstructorParameters = true;
    }

    private static JsonSerializerOptions Create()
    {
        var options = new JsonSerializerOptions();
        Configure(options);
        return options;
    }
}
