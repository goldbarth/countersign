using Countersign.Api.Suggestions;

namespace Countersign.Api.Reviews;

public enum ReviewDecision
{
    Accepted,
    Changed,
    Rejected,
}

/// <summary>What the reviewer decided. The suggestion itself never changes.</summary>
public sealed class Review
{
    public required Guid SuggestionId { get; init; }

    public required ReviewDecision Decision { get; init; }

    /// <summary>The corrected entry, only if the decision is <see cref="ReviewDecision.Changed"/>.</summary>
    public Entry? Entry { get; init; }
}
