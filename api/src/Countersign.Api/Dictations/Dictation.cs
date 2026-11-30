using Countersign.Api.Suggestions;

namespace Countersign.Api.Dictations;

public enum DictationStatus
{
    Waiting,
    Running,
    Ready,
    Failed,
}

public sealed class Dictation
{
    public Guid Id { get; init; } = Guid.CreateVersion7();

    /// <summary>Exactly as it was sent, because the positions of the evidence refer to it.</summary>
    public required string Text { get; init; }

    public DictationStatus Status { get; set; } = DictationStatus.Waiting;

    public required DateTimeOffset CreatedAt { get; init; }

    /// <summary>When the last attempt started. Earlier attempts count as waiting time.</summary>
    public DateTimeOffset? ExtractionStartedAt { get; set; }

    /// <summary>When the suggestions were ready or the extraction failed for good.</summary>
    public DateTimeOffset? ExtractionFinishedAt { get; set; }

    /// <summary>Why the extraction failed.</summary>
    public string? Error { get; set; }

    /// <summary>The model that made the suggestions.</summary>
    public string? Model { get; set; }

    /// <summary>When all suggestions were reviewed. They are always reviewed together.</summary>
    public DateTimeOffset? ReviewedAt { get; set; }

    /// <summary>The review test it belongs to. Null for a normal dictation.</summary>
    public Guid? ReviewTestId { get; init; }

    /// <summary>The gold case it was made from, only in review tests.</summary>
    public string? CaseId { get; init; }

    public List<Suggestion> Suggestions { get; } = [];
}
