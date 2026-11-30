using System.Text.Json;
using Countersign.Api.Dictations;
using Countersign.Api.Reviews;
using Countersign.Api.ReviewTests;
using Countersign.Api.Suggestions;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.ChangeTracking;
using Microsoft.EntityFrameworkCore.Storage.ValueConversion;

namespace Countersign.Api.Data;

public sealed class AppDbContext(DbContextOptions<AppDbContext> options) : DbContext(options)
{
    public DbSet<Dictation> Dictations => Set<Dictation>();

    public DbSet<ReviewTest> ReviewTests => Set<ReviewTest>();

    public DbSet<ReviewLog> ReviewLogs => Set<ReviewLog>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<Dictation>(dictation =>
        {
            // As text, so that the table stays readable and reordering the enum changes nothing.
            dictation.Property(d => d.Status).HasConversion<string>();
            dictation.HasIndex(d => new { d.Status, d.CreatedAt });
            dictation.HasMany(d => d.Suggestions).WithOne().HasForeignKey(s => s.DictationId);
        });
        modelBuilder.Entity<Suggestion>(suggestion =>
        {
            suggestion.ToTable("Suggestions");
            // The keys are set in code. Otherwise, EF would take new suggestions for existing ones.
            suggestion.Property(s => s.Id).ValueGeneratedNever();
            suggestion.HasIndex(s => new { s.DictationId, s.Position }).IsUnique();
            suggestion.Property(s => s.Entry).HasColumnType("jsonb").HasConversion<JsonConverter<Entry>>();
            suggestion.Property(s => s.FactCheck)
                .HasColumnType("jsonb")
                .HasConversion<JsonConverter<FactCheck>>();
            suggestion.Property(s => s.Solution)
                .HasColumnType("jsonb")
                .HasConversion<JsonConverter<Solution>>();
            suggestion.HasOne(s => s.Review).WithOne().HasForeignKey<Review>(r => r.SuggestionId);
        });
        modelBuilder.Entity<Review>(review =>
        {
            review.ToTable("Reviews");
            // At most one review for each suggestion.
            review.HasKey(r => r.SuggestionId);
            review.Property(r => r.Decision).HasConversion<string>();
            review.Property(r => r.Entry).HasColumnType("jsonb").HasConversion<JsonConverter<Entry>>();
        });
        modelBuilder.Entity<ReviewTest>(test =>
        {
            // A set must not be reviewed twice, because its errors would be known. Practice can.
            test.HasIndex(t => t.Name).IsUnique().HasFilter("NOT \"Practice\"");
            test.HasMany(t => t.Dictations).WithOne().HasForeignKey(d => d.ReviewTestId);
        });
        modelBuilder.Entity<ReviewLog>(log =>
        {
            // At most one log for each dictation, because it is reviewed only once.
            log.HasKey(l => l.DictationId);
            log.HasOne<Dictation>().WithOne().HasForeignKey<ReviewLog>(l => l.DictationId);
            log.Property(l => l.Events)
                .HasColumnType("jsonb")
                .HasConversion<JsonConverter<IReadOnlyList<ReviewEvent>>, EventsComparer>();
        });
    }

    private sealed class JsonConverter<T>() : ValueConverter<T, string>(
        value => JsonSerializer.Serialize(value, AppJson.Options),
        json => JsonSerializer.Deserialize<T>(json, AppJson.Options)!);

    /// <summary>A stored log never changes, so it is enough to compare the references.</summary>
    private sealed class EventsComparer() : ValueComparer<IReadOnlyList<ReviewEvent>>(
        (left, right) => ReferenceEquals(left, right),
        events => events.Count);
}
