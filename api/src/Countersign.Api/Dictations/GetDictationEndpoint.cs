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
        var result = await database.Dictations
            .AsNoTracking()
            .Include(dictation => dictation.Suggestions.OrderBy(suggestion => suggestion.Position))
            .ThenInclude(suggestion => suggestion.Review)
            .Select(dictation => new
            {
                Dictation = dictation,
                QueuePosition = dictation.Status == DictationStatus.Waiting
                    ? (int?)(1 + database.Dictations.Count(other =>
                        other.Status == DictationStatus.Waiting
                        && (other.CreatedAt < dictation.CreatedAt
                            || (other.CreatedAt == dictation.CreatedAt
                                && other.Id.CompareTo(dictation.Id) < 0))))
                    : null,
            })
            .SingleOrDefaultAsync(row => row.Dictation.Id == id, ct);
        if (result is null)
        {
            await Send.NotFoundAsync(ct);
            return;
        }

        await Send.OkAsync(ToDetails(result.Dictation, result.QueuePosition), ct);
    }

    private static DictationDetails ToDetails(Dictation dictation, int? queuePosition) => new(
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
            : null,
        queuePosition);

    private static ReviewResponse? ToResponse(Review? review) =>
        review is null ? null : new ReviewResponse(review.Decision, review.Entry);
}
