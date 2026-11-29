using System.Runtime.CompilerServices;
using Countersign.Api.Data;
using Countersign.Api.Extraction;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Npgsql;
using Xunit;

namespace Countersign.Api.Tests;

/// <summary>
/// Runs only with a PostgreSQL server in COUNTERSIGN_TEST_DB, because `make check-fast` has no database.
/// </summary>
[AttributeUsage(AttributeTargets.Method)]
public sealed class DatabaseFactAttribute : FactAttribute
{
    public DatabaseFactAttribute() => Skip = TestDatabase.SkipReason;
}

/// <inheritdoc cref="DatabaseFactAttribute"/>
[AttributeUsage(AttributeTargets.Method)]
public sealed class DatabaseTheoryAttribute : TheoryAttribute
{
    public DatabaseTheoryAttribute() => Skip = TestDatabase.SkipReason;
}

/// <summary>The API with its own new database, which is deleted after the test.</summary>
public sealed class TestDatabase : WebApplicationFactory<Program>
{
    private static readonly string? ServerAddress = Environment.GetEnvironmentVariable("COUNTERSIGN_TEST_DB");

    private readonly string _connection = new NpgsqlConnectionStringBuilder(ServerAddress)
    {
        Database = $"countersign_test_{Guid.NewGuid():N}",
    }.ConnectionString;

    private readonly FakeExtractionService? _extraction;

    /// <summary>The database does not exist until the API or <see cref="CreateAsync"/> creates it.</summary>
    /// <param name="extraction">Without it, the worker does not run and dictations keep waiting.</param>
    public TestDatabase(FakeExtractionService? extraction = null) => _extraction = extraction;

    public static string? SkipReason =>
        string.IsNullOrEmpty(ServerAddress) ? "COUNTERSIGN_TEST_DB is not set." : null;

    public static async Task<TestDatabase> CreateAsync(FakeExtractionService? extraction = null)
    {
        var database = new TestDatabase(extraction);
        // Before the API starts, so that it does not create the database at the same time.
        await database.ChangeAsync(context => context.Database.MigrateAsync());
        return database;
    }

    /// <summary>Changes the database without starting the API.</summary>
    public async Task ChangeAsync(Func<AppDbContext, Task> change)
    {
        await using var context = new AppDbContext(
            new DbContextOptionsBuilder<AppDbContext>().UseNpgsql(_connection).Options);
        await change(context);
    }

    public override async ValueTask DisposeAsync()
    {
        await base.DisposeAsync();
        await ChangeAsync(context => context.Database.EnsureDeletedAsync());
    }

    /// <summary>
    /// A test that starts the API without a <see cref="TestDatabase"/> must never reach the
    /// database used for development: the worker would process its dictations.
    /// </summary>
    [ModuleInitializer]
    internal static void HideDevelopmentDatabase() =>
        Environment.SetEnvironmentVariable(
            "ConnectionStrings__Database", "Host=127.0.0.1;Port=1;Database=none;Username=none");

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseSetting("ConnectionStrings:Database", _connection);
        builder.UseSetting("ExtractionQueue:PollInterval", "00:00:00.02");
        builder.UseSetting("ExtractionQueue:RetryDelay", "00:00:00.02");
        builder.ConfigureTestServices(services =>
        {
            if (_extraction is null)
            {
                services.Remove(services.Single(
                    service => service.ImplementationType == typeof(ExtractionWorker)));
            }
            else
            {
                services.AddHttpClient<ExtractionClient>()
                    .ConfigurePrimaryHttpMessageHandler(() => _extraction);
            }
        });
    }
}
