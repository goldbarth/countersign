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

    /// <summary>Why the extraction failed.</summary>
    public string? Error { get; set; }

    /// <summary>The model that made the suggestions.</summary>
    public string? Model { get; set; }

    /// <summary>When all suggestions were reviewed. They are always reviewed together.</summary>
    public DateTimeOffset? ReviewedAt { get; set; }

    public List<Suggestion> Suggestions { get; } = [];
}
