using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Infrastructure.Persistence;
using MsOptions = Microsoft.Extensions.Options.Options;

namespace Rasid.Api.IntegrationTests.TestSupport;

internal sealed class ClaimerClock : IClock
{
    public ClaimerClock(DateTime utcNow)
    {
        UtcNow = utcNow;
    }

    public DateTime UtcNow { get; set; }
}

internal static class ClaimerHarness
{
    public static readonly DateTime Start = new(2026, 12, 12, 12, 0, 0, DateTimeKind.Utc);

    public static ScanJobClaimer Create(
        AppDbContext context,
        ClaimerClock clock,
        ScanOptions? options = null,
        ITempFileStore? files = null) =>
        new(context, clock, MsOptions.Create(options ?? new ScanOptions()), files ?? TestFiles.Store);

    public static async Task<Guid> SeedUserAsync(string connectionString)
    {
        var user = User.Create($"claimer-{Guid.NewGuid():N}@example.com", "Ali", "hash", Start);

        await using var context = SqlServerFixture.CreateContext(connectionString);
        context.Users.Add(user);
        await context.SaveChangesAsync();

        return user.Id;
    }

    public static async Task<(Guid ScanId, Guid JobId)> SeedScanAsync(
        string connectionString,
        Guid userId,
        DateTime now,
        int deadlineSeconds = 28,
        string content = "hello")
    {
        var scan = Scan.Create(userId, InputType.Text, content, null, now, now.AddSeconds(deadlineSeconds));
        var job = ScanJob.Create(scan.Id, null, now);

        await using var context = SqlServerFixture.CreateContext(connectionString);
        context.Scans.Add(scan);
        context.ScanJobs.Add(job);
        await context.SaveChangesAsync();

        return (scan.Id, job.Id);
    }

    public static async Task<Scan> LoadScanAsync(string connectionString, Guid scanId)
    {
        await using var context = SqlServerFixture.CreateContext(connectionString);

        return await context.Scans.AsNoTracking().Include(x => x.Job).SingleAsync(x => x.Id == scanId);
    }
}
