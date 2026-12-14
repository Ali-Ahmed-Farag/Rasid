using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging.Abstractions;
using Rasid.Api.HostedServices;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Infrastructure.Images;
using Rasid.Infrastructure.Persistence;
using static Rasid.Api.IntegrationTests.TestSupport.ClaimerHarness;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public sealed class JobScavengerTests : IDisposable
{
    private readonly SqlServerFixture _fixture;
    private readonly string _directory = Path.Combine(Path.GetTempPath(), "rasid-scavenger-" + Guid.NewGuid().ToString("N"));
    private readonly TempFileStore _files;

    public JobScavengerTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
        _files = TestFiles.CreateStore(_directory);
    }

    public void Dispose()
    {
        if (Directory.Exists(_directory))
        {
            Directory.Delete(_directory, recursive: true);
        }
    }

    [Fact]
    public async Task Files_without_a_job_are_deleted_only_after_the_grace_period()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var old = await SaveFileAsync(TimeSpan.FromMinutes(2));
        var fresh = await SaveFileAsync(TimeSpan.FromSeconds(10));

        await RunAsync(cs, _files);

        Exists(old).Should().BeFalse();
        Exists(fresh).Should().BeTrue();
    }

    [Fact]
    public async Task File_of_an_active_job_is_kept_until_it_is_15_minutes_old()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var kept = await SaveFileAsync(TimeSpan.FromMinutes(10));
        var expired = await SaveFileAsync(TimeSpan.FromMinutes(16));
        await SeedImageJobAsync(cs, userId, kept);
        await SeedImageJobAsync(cs, userId, expired);

        await RunAsync(cs, _files);

        Exists(kept).Should().BeTrue();
        Exists(expired).Should().BeFalse();
    }

    [Theory]
    [InlineData(JobState.Completed)]
    [InlineData(JobState.Failed)]
    [InlineData(JobState.Cancelled)]
    public async Task Finished_jobs_are_purged_after_24_hours_and_the_scan_stays(JobState state)
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var old = await SeedScanAsync(cs, userId, Start);
        var recent = await SeedScanAsync(cs, userId, Start);
        var queued = await SeedScanAsync(cs, userId, Start);
        await SetJobAsync(cs, old.JobId, state, Start.AddHours(-25));
        await SetJobAsync(cs, recent.JobId, state, Start.AddHours(-23));
        await SetJobAsync(cs, queued.JobId, JobState.Queued, Start.AddHours(-25));

        await RunAsync(cs, _files);

        (await LoadScanAsync(cs, old.ScanId)).Job.Should().BeNull();
        (await LoadScanAsync(cs, recent.ScanId)).Job.Should().NotBeNull();
        (await LoadScanAsync(cs, queued.ScanId)).Job.Should().NotBeNull();
    }

    [Fact]
    public async Task One_failing_file_does_not_stop_the_others_or_the_job_purge()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);
        var finished = await SeedScanAsync(cs, userId, Start);
        await SetJobAsync(cs, finished.JobId, JobState.Completed, Start.AddHours(-25));
        var first = await SaveFileAsync(TimeSpan.FromMinutes(20));
        var second = await SaveFileAsync(TimeSpan.FromMinutes(20));
        var failing = new FailingStore(_files, first);

        await RunAsync(cs, failing);

        Exists(first).Should().BeTrue();
        Exists(second).Should().BeFalse();
        (await LoadScanAsync(cs, finished.ScanId)).Job.Should().BeNull();
    }

    private static async Task RunAsync(string connectionString, ITempFileStore files)
    {
        var clock = new ClaimerClock(Start);
        var services = new ServiceCollection();
        services.AddSingleton<IClock>(clock);
        services.AddSingleton(files);
        services.AddScoped(_ => SqlServerFixture.CreateContext(connectionString));
        services.AddScoped<IAppDbContext>(provider => provider.GetRequiredService<AppDbContext>());
        services.AddScoped<IScanJobClaimer>(provider => Create(provider.GetRequiredService<AppDbContext>(), clock, files: files));

        await using var provider = services.BuildServiceProvider();
        using var scavenger = new JobScavenger(
            provider.GetRequiredService<IServiceScopeFactory>(),
            NullLogger<JobScavenger>.Instance);

        await scavenger.RunOnceAsync(CancellationToken.None);
    }

    private async Task<string> SaveFileAsync(TimeSpan age)
    {
        using var content = new MemoryStream([1, 2, 3]);
        var fileRef = await _files.SaveAsync(content, CancellationToken.None);
        File.SetLastWriteTimeUtc(PathFor(fileRef), Start - age);

        return fileRef;
    }

    private string PathFor(string fileRef) => Path.Combine(_directory, fileRef + ".tmp");

    private bool Exists(string fileRef) => File.Exists(PathFor(fileRef));

    private static async Task SeedImageJobAsync(string connectionString, Guid userId, string fileRef)
    {
        var scan = Scan.Create(userId, InputType.Image, null, fileRef, Start, Start.AddSeconds(85));

        await using var context = SqlServerFixture.CreateContext(connectionString);
        context.Scans.Add(scan);
        context.ScanJobs.Add(ScanJob.Create(scan.Id, fileRef, Start));
        await context.SaveChangesAsync();
    }

    private static async Task SetJobAsync(string connectionString, Guid jobId, JobState state, DateTime updatedAt)
    {
        await using var context = SqlServerFixture.CreateContext(connectionString);
        var name = state.ToString();

        await context.Database.ExecuteSqlInterpolatedAsync(
            $"UPDATE dbo.ScanJobs SET State = {name}, UpdatedAt = {updatedAt} WHERE Id = {jobId}");
    }

    /// <summary>بيرمي عند مسح ملف واحد بعينه.</summary>
    private sealed class FailingStore(ITempFileStore inner, string failingRef) : ITempFileStore
    {
        public Task<string> SaveAsync(Stream content, CancellationToken cancellationToken) =>
            inner.SaveAsync(content, cancellationToken);

        public Stream OpenRead(string fileRef) => inner.OpenRead(fileRef);

        public Task DeleteAsync(string fileRef, CancellationToken cancellationToken) =>
            fileRef == failingRef
                ? Task.FromException(new IOException("locked"))
                : inner.DeleteAsync(fileRef, cancellationToken);

        public Task<IReadOnlyList<string>> ListOrphansAsync(DateTime olderThanUtc, CancellationToken cancellationToken) =>
            inner.ListOrphansAsync(olderThanUtc, cancellationToken);
    }
}
