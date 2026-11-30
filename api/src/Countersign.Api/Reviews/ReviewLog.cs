namespace Countersign.Api.Reviews;

/// <summary>How a review went, only for the measurement (docs/messung.md).</summary>
public sealed class ReviewLog
{
    public required Guid DictationId { get; init; }

    /// <summary>The state of the web app, so that later measurements can be compared.</summary>
    public required string InterfaceVersion { get; init; }

    /// <summary>From the first visible suggestion until the review was sent, without pauses.</summary>
    public required long ActiveMs { get; init; }

    /// <summary>The suggestions in the compact part. Null in logs from before this was recorded.</summary>
    public List<Guid>? CompactSuggestionIds { get; init; }

    /// <summary>Every decision in order, also those that were changed later.</summary>
    public required IReadOnlyList<ReviewEvent> Events { get; init; }
}

/// <param name="ActiveMs">The review time so far, like <see cref="ReviewLog.ActiveMs"/>.</param>
public sealed record ReviewEvent(Guid SuggestionId, ReviewDecision Decision, long ActiveMs);
