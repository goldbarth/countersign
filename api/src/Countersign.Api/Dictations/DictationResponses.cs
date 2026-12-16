using Countersign.Api.Reviews;
using Countersign.Api.Suggestions;

namespace Countersign.Api.Dictations;

/// <param name="IsTest">Whether it belongs to a review test.</param>
public sealed record DictationSummary(
    Guid Id,
    DictationStatus Status,
    DateTimeOffset CreatedAt,
    DateTimeOffset? ReviewedAt,
    string TextPreview,
    int? SuggestionCount,
    int? CloseReviewCount,
    bool IsTest,
    int? QueuePosition = null);

/// <param name="IsTest">Whether it belongs to a review test.</param>
/// <param name="Suggestions">Null until the dictation is ready. Empty if nothing was found.</param>
public sealed record DictationDetails(
    Guid Id,
    DictationStatus Status,
    DateTimeOffset CreatedAt,
    DateTimeOffset? ReviewedAt,
    bool IsTest,
    string Text,
    string? Error,
    string? Model,
    IReadOnlyList<SuggestionResponse>? Suggestions,
    int? QueuePosition);

/// <param name="Entry">As extracted. A correction is in <paramref name="Review"/>.</param>
public sealed record SuggestionResponse(
    Guid Id,
    Entry Entry,
    string Evidence,
    double Confidence,
    FactCheck FactCheck,
    ReviewResponse? Review);

public sealed record ReviewResponse(ReviewDecision Decision, Entry? Entry);
