using System.Text.Json.Serialization;

namespace Countersign.Api.Suggestions;

/// <summary>
/// Same format as in the extraction service (models.py). Values stay exactly as dictated.
/// </summary>
[JsonPolymorphic(TypeDiscriminatorPropertyName = "resource_type")]
[JsonDerivedType(typeof(Condition), nameof(Condition))]
[JsonDerivedType(typeof(MedicationStatement), nameof(MedicationStatement))]
[JsonDerivedType(typeof(Observation), nameof(Observation))]
public abstract record Entry
{
    public required string Name { get; init; }
}

public enum VerificationStatus
{
    Confirmed,
    Provisional,
    Refuted,
}

public enum ClinicalStatus
{
    Active,
    Resolved,
}

public sealed record Condition : Entry
{
    public required VerificationStatus VerificationStatus { get; init; }

    public required ClinicalStatus? ClinicalStatus { get; init; }
}

public enum MedicationStatus
{
    Active,
    Intended,
    Stopped,

    [JsonStringEnumMemberName("not-taken")]
    NotTaken,
}

public sealed record MedicationStatement : Entry
{
    public required MedicationStatus Status { get; init; }

    public required string? Dose { get; init; }

    public required string? DoseUnit { get; init; }

    public required string? Frequency { get; init; }

    public required string? Duration { get; init; }
}

public enum Presence
{
    Present,
    Absent,
}

public sealed record Observation : Entry
{
    public required Presence Presence { get; init; }

    public required string? Value { get; init; }

    public required string? Unit { get; init; }
}
