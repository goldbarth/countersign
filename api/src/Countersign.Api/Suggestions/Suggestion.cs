using Countersign.Api.Reviews;
using Countersign.Api.ReviewTests;

namespace Countersign.Api.Suggestions;

public enum FactCheckStatus
{
    Supported,
    Unsupported,
}

/// <param name="Start">Position of the evidence in Unicode code points, not in UTF-16 units.</param>
/// <param name="End">Like <paramref name="Start"/>; the first position after the evidence.</param>
public sealed record FactCheck(
    FactCheckStatus Status, IReadOnlyList<string> Problems, int? Start, int? End);

public sealed class Suggestion
{
    public Guid Id { get; init; } = Guid.CreateVersion7();

    public Guid DictationId { get; init; }

    /// <summary>Place in the answer of the extraction service.</summary>
    public required int Position { get; init; }

    public required Entry Entry { get; init; }

    public required string Evidence { get; init; }

    public required double Confidence { get; init; }

    public required FactCheck FactCheck { get; init; }

    public Review? Review { get; init; }

    /// <summary>Only in review tests. Never part of the answer for a dictation.</summary>
    public Solution? Solution { get; init; }
}
