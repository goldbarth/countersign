using FastEndpoints;

namespace Countersign.Api.Extraction;

/// <summary>Called when the app opens, so that the first extraction does not wait for the model.</summary>
public sealed class LoadModelEndpoint(ExtractionClient extraction) : EndpointWithoutRequest
{
    public override void Configure()
    {
        Post("/model/load");
        AllowAnonymous();
    }

    public override async Task HandleAsync(CancellationToken ct)
    {
        try
        {
            await extraction.LoadModelAsync(ct);
        }
        catch (ExtractionServiceException error)
        {
            AddError(error.Message);
            await Send.ErrorsAsync(StatusCodes.Status503ServiceUnavailable, ct);
            return;
        }

        await Send.NoContentAsync(ct);
    }
}
