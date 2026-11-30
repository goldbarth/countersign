using Countersign.Api.Data;
using Countersign.Api.Dictations;
using Countersign.Api.Extraction;
using Countersign.Api.Suggestions;
using FastEndpoints;
using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace Countersign.Api.ReviewTests;

/// <summary>Same format as in the extraction service (review_sets.py).</summary>
public sealed record LoadReviewTestRequest(
    string Name, bool Practice, string Model, IReadOnlyList<SetDictation> Dictations);

public sealed record SetDictation(
    string CaseId, string Text, IReadOnlyList<SetSuggestion> Suggestions);

public sealed record SetSuggestion(ExtractedSuggestion Suggestion, bool Correct, PlantedError? Error);

public sealed record LoadReviewTestResponse(Guid Id);

public sealed class LoadReviewTestValidator : Validator<LoadReviewTestRequest>
{
    public LoadReviewTestValidator()
    {
        RuleFor(request => request.Name).NotEmpty();
        RuleFor(request => request.Dictations).NotEmpty();
        RuleForEach(request => request.Dictations).NotNull().ChildRules(dictation =>
        {
            dictation.RuleFor(d => d.CaseId).NotEmpty();
            dictation.RuleFor(d => d.Text).NotEmpty();
            dictation.RuleForEach(d => d.Suggestions).NotNull();
        });
    }
}

/// <summary>Stores a set as dictations that are ready at once, without an extraction.</summary>
public sealed class LoadReviewTestEndpoint(AppDbContext database)
    : Endpoint<LoadReviewTestRequest, LoadReviewTestResponse>
{
    public override void Configure()
    {
        Post("/review-tests");
        AllowAnonymous();
    }

    public override async Task HandleAsync(LoadReviewTestRequest req, CancellationToken ct)
    {
        var now = DateTimeOffset.UtcNow;
        var test = new ReviewTest { Name = req.Name, Practice = req.Practice, CreatedAt = now };
        // The list shows the newest first, so the first dictation of the set gets the latest time.
        test.Dictations.AddRange(req.Dictations.Select((dictation, index) =>
            ToDictation(dictation, req.Model, now.AddMilliseconds(-index))));
        database.Add(test);
        try
        {
            await database.SaveChangesAsync(ct);
        }
        catch (DbUpdateException error) when (
            error.InnerException is PostgresException { SqlState: PostgresErrorCodes.UniqueViolation })
        {
            AddError("The set was already loaded.");
            await Send.ErrorsAsync(StatusCodes.Status409Conflict, ct);
            return;
        }

        await Send.ResponseAsync(new LoadReviewTestResponse(test.Id), StatusCodes.Status201Created, ct);
    }

    private static Dictation ToDictation(SetDictation source, string model, DateTimeOffset createdAt)
    {
        var dictation = new Dictation
        {
            Text = source.Text,
            Status = DictationStatus.Ready,
            CreatedAt = createdAt,
            Model = model,
            CaseId = source.CaseId,
        };
        dictation.Suggestions.AddRange(source.Suggestions.Select((item, position) => new Suggestion
        {
            Position = position,
            Entry = item.Suggestion.Entry,
            Evidence = item.Suggestion.Evidence,
            Confidence = item.Suggestion.Confidence,
            FactCheck = item.Suggestion.FactCheck,
            Solution = new Solution(item.Correct, item.Error),
        }));
        return dictation;
    }
}
