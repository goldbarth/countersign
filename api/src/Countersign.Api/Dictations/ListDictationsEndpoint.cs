using Countersign.Api.Data;
using FastEndpoints;
using Microsoft.EntityFrameworkCore;

namespace Countersign.Api.Dictations;

/// <summary>Newest first and without the texts.</summary>
public sealed class ListDictationsEndpoint(AppDbContext database)
    : EndpointWithoutRequest<List<DictationSummary>>
{
    public override void Configure()
    {
        Get("/dictations");
        AllowAnonymous();
    }

    public override async Task HandleAsync(CancellationToken ct)
    {
        var dictations = await database.Dictations
            .OrderByDescending(dictation => dictation.CreatedAt)
            .ThenByDescending(dictation => dictation.Id)
            .Select(dictation => new DictationSummary(
                dictation.Id,
                dictation.Status,
                dictation.CreatedAt,
                dictation.ReviewedAt,
                dictation.ReviewTestId != null))
            .ToListAsync(ct);
        await Send.OkAsync(dictations, ct);
    }
}
