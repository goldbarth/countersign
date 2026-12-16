using Countersign.Api.Data;
using Countersign.Api.Suggestions;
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
        var rows = await database.Dictations
            .OrderByDescending(dictation => dictation.CreatedAt)
            .ThenByDescending(dictation => dictation.Id)
            .Select(dictation => new
            {
                dictation.Id,
                dictation.Status,
                dictation.CreatedAt,
                dictation.ReviewedAt,
                TextPreview = dictation.Text.Length > 160
                    ? dictation.Text.Substring(0, 160)
                    : dictation.Text,
                IsTest = dictation.ReviewTestId != null,
                Suggestions = dictation.Suggestions
                    .Select(suggestion => new { suggestion.Confidence, suggestion.FactCheck })
                    .ToList(),
            })
            .ToListAsync(ct);

        var queuePositions = rows
            .Where(row => row.Status == DictationStatus.Waiting)
            .Reverse()
            .Select((row, index) => (row.Id, Position: index + 1))
            .ToDictionary(item => item.Id, item => item.Position);

        var dictations = rows.Select(row =>
        {
            var isReady = row.Status == DictationStatus.Ready;

            return new DictationSummary(
                row.Id,
                row.Status,
                row.CreatedAt,
                row.ReviewedAt,
                row.TextPreview,
                SuggestionCount: isReady ? row.Suggestions.Count : null,
                CloseReviewCount: isReady
                    ? row.Suggestions.Count(suggestion =>
                        suggestion.FactCheck.Status == FactCheckStatus.Unsupported
                        || suggestion.Confidence < 0.90)
                    : null,
                IsTest: row.IsTest,
                QueuePosition: queuePositions.TryGetValue(row.Id, out var position)
                    ? position
                    : null);
        }).ToList();

        await Send.OkAsync(dictations, ct);
    }
}
