using Countersign.Api.Data;
using Countersign.Api.Dictations;
using Countersign.Api.Suggestions;
using FastEndpoints;
using FluentValidation;
using Microsoft.EntityFrameworkCore;

namespace Countersign.Api.Reviews;

public sealed record ReviewItem(Guid SuggestionId, ReviewDecision Decision, Entry? Entry = null);

/// <inheritdoc cref="ReviewLog"/>
public sealed record ReviewLogRequest(
    string InterfaceVersion,
    long ActiveMs,
    IReadOnlyList<Guid> CompactSuggestionIds,
    IReadOnlyList<ReviewEvent> Events);

/// <param name="Log">Only required in review tests. Others are also valid without a measurement.</param>
public sealed record ReviewDictationRequest(
    IReadOnlyList<ReviewItem> Decisions, ReviewLogRequest? Log = null);

public sealed class ReviewDictationValidator : Validator<ReviewDictationRequest>
{
    public ReviewDictationValidator()
    {
        RuleForEach(request => request.Decisions).NotNull().ChildRules(item =>
        {
            item.RuleFor(i => i.Entry)
                .Must((i, entry) => (i.Decision == ReviewDecision.Changed) == (entry is not null))
                .WithMessage("A changed suggestion needs an entry, the others must not have one.");
            item.RuleFor(i => i.Entry!.Name)
                .NotEmpty()
                .When(i => i.Entry is not null)
                .WithMessage("The entry has no name.");
        });
        When(request => request.Log is not null, () =>
        {
            RuleFor(request => request.Log!.InterfaceVersion)
                .NotEmpty()
                .WithMessage("The log has no interface version.");
            RuleFor(request => request.Log!)
                .Must(HasValidTimes)
                .WithMessage("The times in the log are not valid.");
            RuleFor(request => request.Log!)
                .Must((request, log) => MatchesDecisions(log, request.Decisions))
                .WithMessage("The log does not match the decisions.");
        });
    }

    /// <summary>From 0 to the end of the review, and never backwards.</summary>
    private static bool HasValidTimes(ReviewLogRequest log)
    {
        // A missing event is reported by MatchesDecisions.
        long[] times = [0, .. log.Events.Where(e => e is not null).Select(e => e.ActiveMs), log.ActiveMs];
        return times.Zip(times.Skip(1)).All(pair => pair.First <= pair.Second);
    }

    /// <summary>
    /// The last event of every suggestion must be its decision, and the compact suggestions
    /// must be part of the review.
    /// </summary>
    private static bool MatchesDecisions(ReviewLogRequest log, IReadOnlyList<ReviewItem> decisions)
    {
        if (log.Events.Contains(null!) || decisions.Contains(null!))
        {
            return false;
        }

        var last = log.Events
            .GroupBy(e => e.SuggestionId)
            .Select(events => (events.Key, events.Last().Decision));
        return last.ToHashSet().SetEquals(decisions.Select(item => (item.SuggestionId, item.Decision)))
            && !log.CompactSuggestionIds.Except(decisions.Select(item => item.SuggestionId)).Any();
    }
}

/// <summary>Stores the decisions on all suggestions of a dictation together, and only once.</summary>
public sealed class ReviewDictationEndpoint(AppDbContext database) : Endpoint<ReviewDictationRequest>
{
    public override void Configure()
    {
        Post("/dictations/{id:guid}/review");
        AllowAnonymous();
    }

    public override async Task HandleAsync(ReviewDictationRequest req, CancellationToken ct)
    {
        var id = Route<Guid>("id");
        var dictation = await database.Dictations
            .AsNoTracking()
            .Include(dictation => dictation.Suggestions)
            .SingleOrDefaultAsync(dictation => dictation.Id == id, ct);
        if (dictation is null)
        {
            await Send.NotFoundAsync(ct);
            return;
        }

        if (dictation.Status != DictationStatus.Ready)
        {
            await SendErrorAsync("The dictation is not ready.", StatusCodes.Status409Conflict, ct);
            return;
        }

        // It can be reviewed only once, so without a log its measurement would be lost.
        if (dictation.ReviewTestId is not null && req.Log is null)
        {
            await SendErrorAsync("A review test needs a log.", StatusCodes.Status400BadRequest, ct);
            return;
        }

        // Finds missing, unknown and repeated suggestions.
        var reviewed = req.Decisions.Select(item => item.SuggestionId).Order();
        if (!reviewed.SequenceEqual(dictation.Suggestions.Select(suggestion => suggestion.Id).Order()))
        {
            await SendErrorAsync(
                "Every suggestion needs exactly one decision.", StatusCodes.Status400BadRequest, ct);
            return;
        }

        await using var transaction = await database.Database.BeginTransactionAsync(ct);
        // If two reviews arrive at the same time, the second one waits here and changes no row.
        var changedRows = await database.Dictations
            .Where(dictation => dictation.Id == id && dictation.ReviewedAt == null)
            .ExecuteUpdateAsync(
                set => set.SetProperty(dictation => dictation.ReviewedAt, DateTimeOffset.UtcNow), ct);
        if (changedRows == 0)
        {
            await SendErrorAsync(
                "The dictation is already reviewed.", StatusCodes.Status409Conflict, ct);
            return;
        }

        database.AddRange(req.Decisions.Select(item => new Review
        {
            SuggestionId = item.SuggestionId,
            Decision = item.Decision,
            Entry = item.Entry,
        }));
        if (req.Log is { } log)
        {
            database.Add(new ReviewLog
            {
                DictationId = id,
                InterfaceVersion = log.InterfaceVersion,
                ActiveMs = log.ActiveMs,
                CompactSuggestionIds = [.. log.CompactSuggestionIds],
                Events = log.Events,
            });
        }

        await database.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);
        await Send.NoContentAsync(ct);
    }

    private async Task SendErrorAsync(string message, int status, CancellationToken ct)
    {
        AddError(message);
        await Send.ErrorsAsync(status, ct);
    }
}
