using Countersign.Api.Data;
using Countersign.Api.Dictations;
using Countersign.Api.Reviews;
using Countersign.Api.ReviewTests;
using Countersign.Api.Suggestions;
using FastEndpoints;
using Microsoft.EntityFrameworkCore;

namespace Countersign.Api.Measurements;

public sealed record MeasurementsResponse(
    IReadOnlyList<MeasuredTest> Tests, IReadOnlyList<MeasuredDictation> Dictations);

public sealed record MeasuredTest(Guid Id, string Name, bool Practice, DateTimeOffset CreatedAt);

/// <param name="ReviewTestId">Null for a normal dictation.</param>
/// <param name="Log">Null if it was reviewed before there were logs.</param>
public sealed record MeasuredDictation(
    Guid Id,
    Guid? ReviewTestId,
    string? CaseId,
    string? Model,
    DateTimeOffset CreatedAt,
    DateTimeOffset? ExtractionStartedAt,
    DateTimeOffset? ExtractionFinishedAt,
    DateTimeOffset? ReviewedAt,
    ReviewLog? Log,
    IReadOnlyList<MeasuredSuggestion> Suggestions);

public sealed record MeasuredSuggestion(
    Guid Id,
    Entry Entry,
    string Evidence,
    double Confidence,
    FactCheck FactCheck,
    ReviewResponse? Review,
    Solution? Solution);

/// <summary>
/// The data for the report: all reviewed dictations. A test is left out until all of its
/// dictations are reviewed, because its solution would reveal the planted errors.
/// </summary>
public sealed class GetMeasurementsEndpoint(AppDbContext database)
    : EndpointWithoutRequest<MeasurementsResponse>
{
    public override void Configure()
    {
        Get("/measurements");
        AllowAnonymous();
    }

    public override async Task HandleAsync(CancellationToken ct)
    {
        var tests = await database.ReviewTests
            .Where(test => test.Dictations.All(dictation => dictation.ReviewedAt != null))
            .OrderBy(test => test.CreatedAt)
            .Select(test => new MeasuredTest(test.Id, test.Name, test.Practice, test.CreatedAt))
            .ToListAsync(ct);
        var finished = tests.Select(test => (Guid?)test.Id).ToList();
        var dictations = await database.Dictations
            .AsNoTracking()
            .Include(dictation => dictation.Suggestions.OrderBy(suggestion => suggestion.Position))
            .ThenInclude(suggestion => suggestion.Review)
            .Where(dictation => dictation.ReviewedAt != null
                && (dictation.ReviewTestId == null || finished.Contains(dictation.ReviewTestId)))
            .OrderBy(dictation => dictation.CreatedAt)
            .ToListAsync(ct);
        var logs = await database.ReviewLogs.AsNoTracking().ToDictionaryAsync(log => log.DictationId, ct);

        await Send.OkAsync(
            new MeasurementsResponse(
                tests,
                [.. dictations.Select(dictation =>
                    ToMeasured(dictation, logs.GetValueOrDefault(dictation.Id)))]),
            ct);
    }

    private static MeasuredDictation ToMeasured(Dictation dictation, ReviewLog? log) => new(
        dictation.Id,
        dictation.ReviewTestId,
        dictation.CaseId,
        dictation.Model,
        dictation.CreatedAt,
        dictation.ExtractionStartedAt,
        dictation.ExtractionFinishedAt,
        dictation.ReviewedAt,
        log,
        [.. dictation.Suggestions.Select(suggestion => new MeasuredSuggestion(
            suggestion.Id,
            suggestion.Entry,
            suggestion.Evidence,
            suggestion.Confidence,
            suggestion.FactCheck,
            suggestion.Review is { } review ? new ReviewResponse(review.Decision, review.Entry) : null,
            suggestion.Solution))]);
}
