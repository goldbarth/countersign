namespace Countersign.Api.Extraction;

public sealed class ExtractionQueueOptions
{
    /// <summary>How often the worker looks for a new dictation.</summary>
    public TimeSpan PollInterval { get; set; } = TimeSpan.FromSeconds(1);

    /// <summary>Pause after the database or the extraction service was not available.</summary>
    public TimeSpan RetryDelay { get; set; } = TimeSpan.FromSeconds(5);
}
