using Countersign.Api.Dictations;
using Countersign.Api.Suggestions;

namespace Countersign.Api.ReviewTests;

/// <summary>Dictations with planted errors that are reviewed together (docs/messung.md).</summary>
public sealed class ReviewTest
{
    public Guid Id { get; init; } = Guid.CreateVersion7();

    /// <summary>The name of the set, from the extraction service (review_sets.py).</summary>
    public required string Name { get; init; }

    /// <summary>Can be loaded again and does not count in the report.</summary>
    public required bool Practice { get; init; }

    public required DateTimeOffset CreatedAt { get; init; }

    public List<Dictation> Dictations { get; } = [];
}

public enum ErrorKind
{
    Negation,
    Certainty,
    Dose,
    MedicationStatus,
    Invented,
}

/// <param name="Original">Before the error was planted. Null if the whole entry is invented.</param>
public sealed record PlantedError(ErrorKind Kind, Entry? Original);

/// <summary>Must stay secret until all dictations of the test are reviewed.</summary>
/// <param name="Correct">Whether the gold standard agrees with the suggestion as it is shown.</param>
public sealed record Solution(bool Correct, PlantedError? Error);
