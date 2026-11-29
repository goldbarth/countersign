using Countersign.Api.Data;
using Countersign.Api.Dictations;
using Countersign.Api.Suggestions;
using FastEndpoints;
using FluentValidation;
using Microsoft.EntityFrameworkCore;

namespace Countersign.Api.Reviews;

public sealed record ReviewItem(Guid SuggestionId, ReviewDecision Decision, Entry? Entry = null);

public sealed record ReviewDictationRequest(IReadOnlyList<ReviewItem> Decisions);

public sealed class ReviewDictationValidator : Validator<ReviewDictationRequest>
{
    public ReviewDictationValidator() =>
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
