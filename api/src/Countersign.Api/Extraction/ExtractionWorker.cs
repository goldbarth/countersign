using Countersign.Api.Data;
using Countersign.Api.Dictations;
using Countersign.Api.Suggestions;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Npgsql;

namespace Countersign.Api.Extraction;

/// <summary>
/// Works through the waiting dictations, one at a time. The table of dictations is the queue.
/// </summary>
public sealed partial class ExtractionWorker(
    IServiceScopeFactory scopes,
    IOptions<ExtractionQueueOptions> options,
    ILogger<ExtractionWorker> logger) : BackgroundService
{
    // Any fixed number works, as long as nothing else in this database locks the same one.
    private const long LockKey = 20261129;

    /// <summary>
    /// Runs before the server accepts requests, so that the first dictation finds its table.
    /// Without a database, the API still starts, and <see cref="RunAsync"/> migrates later.
    /// </summary>
    public override async Task StartAsync(CancellationToken cancellationToken)
    {
        try
        {
            await using var scope = scopes.CreateAsyncScope();
            await scope.ServiceProvider.GetRequiredService<AppDbContext>()
                .Database.MigrateAsync(cancellationToken);
        }
        catch (Exception error) when (!cancellationToken.IsCancellationRequested)
        {
            LogNotMigrated(error);
        }

        await base.StartAsync(cancellationToken);
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        while (true)
        {
            try
            {
                await RunAsync(stoppingToken);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                return;
            }
            catch (Exception error)
            {
                // Usually the database is not available. The API itself keeps running.
                LogInterrupted(error, options.Value.RetryDelay);
            }

            await Task.Delay(options.Value.RetryDelay, stoppingToken);
        }
    }

    private async Task RunAsync(CancellationToken ct)
    {
        await using var scope = scopes.CreateAsyncScope();
        var database = scope.ServiceProvider.GetRequiredService<AppDbContext>();
        var extraction = scope.ServiceProvider.GetRequiredService<ExtractionClient>();
        await database.Database.MigrateAsync(ct);

        // The lock belongs to the connection. It stays open and is used for all the work, so
        // PostgreSQL releases the lock if this process crashes.
        await database.Database.OpenConnectionAsync(ct);
        try
        {
            while (!await TryLockAsync(database, ct))
            {
                await Task.Delay(options.Value.PollInterval, ct);
            }

            // Only the owner of the lock extracts, so these were interrupted.
            await database.Dictations
                .Where(dictation => dictation.Status == DictationStatus.Running)
                .ExecuteUpdateAsync(
                    set => set.SetProperty(dictation => dictation.Status, DictationStatus.Waiting), ct);

            while (true)
            {
                await Task.Delay(await ProcessNextAsync(database, extraction, ct), ct);
            }
        }
        finally
        {
            // Closing only returns the connection to the pool, which would keep the lock.
            if (database.Database.GetDbConnection().State == System.Data.ConnectionState.Open)
            {
                await database.Database.ExecuteSqlAsync(
                    $"SELECT pg_advisory_unlock_all()", CancellationToken.None);
            }
        }
    }

    /// <summary>Makes sure that only one worker runs, even if the API is started twice.</summary>
    private static async Task<bool> TryLockAsync(AppDbContext database, CancellationToken ct)
    {
        var result = await database.Database
            .SqlQuery<bool>($"SELECT pg_try_advisory_lock({LockKey}) AS \"Value\"")
            .ToListAsync(ct);
        return result.Single();
    }

    /// <returns>How long to wait before the next dictation.</returns>
    private async Task<TimeSpan> ProcessNextAsync(
        AppDbContext database, ExtractionClient extraction, CancellationToken ct)
    {
        database.ChangeTracker.Clear();
        var dictation = await database.Dictations
            .Where(dictation => dictation.Status == DictationStatus.Waiting)
            .OrderBy(dictation => dictation.CreatedAt)
            .ThenBy(dictation => dictation.Id)
            .FirstOrDefaultAsync(ct);
        if (dictation is null)
        {
            return options.Value.PollInterval;
        }

        dictation.Status = DictationStatus.Running;
        dictation.ExtractionStartedAt = DateTimeOffset.UtcNow;
        await database.SaveChangesAsync(ct);
        try
        {
            var result = await extraction.ExtractAsync(dictation.Text, ct);
            dictation.Model = result.Model;
            dictation.Suggestions.AddRange(result.Suggestions.Select(ToSuggestion));
            dictation.Status = DictationStatus.Ready;
            dictation.ExtractionFinishedAt = DateTimeOffset.UtcNow;
            // One transaction: either everything is stored or nothing.
            await database.SaveChangesAsync(ct);
        }
        catch (ExtractionServiceException error) when (error.CanRetry)
        {
            LogUnavailable(error.Message, options.Value.RetryDelay);
            dictation.Status = DictationStatus.Waiting;
            await database.SaveChangesAsync(ct);
            return options.Value.RetryDelay;
        }
        catch (ExtractionServiceException error)
        {
            await FailAsync(database, dictation.Id, error.Message, ct);
        }
        // Class 22 means that PostgreSQL cannot store a value. The same answer would fail again.
        catch (DbUpdateException error) when (
            error.InnerException is PostgresException postgres
            && postgres.SqlState.StartsWith("22", StringComparison.Ordinal))
        {
            await FailAsync(
                database,
                dictation.Id,
                $"The suggestions could not be stored: {postgres.MessageText}",
                ct);
        }

        return TimeSpan.Zero;
    }

    private static Suggestion ToSuggestion(ExtractedSuggestion suggestion, int position) => new()
    {
        Position = position,
        Entry = suggestion.Entry,
        Evidence = suggestion.Evidence,
        Confidence = suggestion.Confidence,
        FactCheck = suggestion.FactCheck,
    };

    private async Task FailAsync(AppDbContext database, Guid id, string reason, CancellationToken ct)
    {
        LogFailed(id, reason);
        // PostgreSQL cannot store this character, and the reason can come from the service.
        var storable = reason.Replace("\0", "", StringComparison.Ordinal);
        // Not through the change tracker, which still holds the suggestions that cannot be stored.
        await database.Dictations
            .Where(dictation => dictation.Id == id)
            .ExecuteUpdateAsync(
                set => set
                    .SetProperty(dictation => dictation.Status, DictationStatus.Failed)
                    .SetProperty(dictation => dictation.ExtractionFinishedAt, DateTimeOffset.UtcNow)
                    .SetProperty(dictation => dictation.Error, storable),
                ct);
    }

    [LoggerMessage(LogLevel.Error, "The database could not be prepared. The queue tries again.")]
    private partial void LogNotMigrated(Exception error);

    [LoggerMessage(LogLevel.Error, "The extraction queue was interrupted. It starts again in {Delay}.")]
    private partial void LogInterrupted(Exception error, TimeSpan delay);

    [LoggerMessage(LogLevel.Warning, "The model is not available: {Reason} Next try in {Delay}.")]
    private partial void LogUnavailable(string reason, TimeSpan delay);

    [LoggerMessage(LogLevel.Warning, "The extraction of dictation {Id} failed: {Reason}")]
    private partial void LogFailed(Guid id, string reason);
}
