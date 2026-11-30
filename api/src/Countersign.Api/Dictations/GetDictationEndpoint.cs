using Countersign.Api.Data;
using Countersign.Api.Reviews;
using FastEndpoints;
using Microsoft.EntityFrameworkCore;

namespace Countersign.Api.Dictations;

/// <summary>Returns the text in every status, so that it can be read during the extraction.</summary>
public sealed class GetDictationEndpoint(AppDbContext database)
    : EndpointWithoutRequest<DictationDetails>
{
    public override void Configure()
    {
        Get("/dictations/{id:guid}");
        AllowAnonymous();
    }

    public override async Task HandleAsync(CancellationToken ct)
    {
        var id = Route<Guid>("id");
        var dictation = await database.Dictations
            .AsNoTracking()
            .Include(dictation => dictation.Suggestions.OrderBy(suggestion => suggestion.Position))
            .ThenInclude(suggestion => suggestion.Review)
            .SingleOrDefaultAsync(dictation => dictation.Id == id, ct);
        if (dictation is null)
        {
            await Send.NotFoundAsync(ct);
            return;
        }

        await Send.OkAsync(ToDetails(dictation), ct);
    }

    private static DictationDetails ToDetails(Dictation dictation) => new(
        dictation.Id,
        dictation.Status,
        dictation.CreatedAt,
        dictation.ReviewedAt,
        dictation.ReviewTestId is not null,
        dictation.Text,
        dictation.Error,
        dictation.Model,
        dictation.Status == DictationStatus.Ready
            ? [.. dictation.Suggestions.Select(suggestion => new SuggestionResponse(
                suggestion.Id,
                suggestion.Entry,
                suggestion.Evidence,
                suggestion.Confidence,
                suggestion.FactCheck,
                ToResponse(suggestion.Review)))]
            : null);

    private static ReviewResponse? ToResponse(Review? review) =>
        review is null ? null : new ReviewResponse(review.Decision, review.Entry);
}
