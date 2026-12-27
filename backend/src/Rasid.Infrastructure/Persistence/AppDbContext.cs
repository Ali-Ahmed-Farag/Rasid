using System.Data;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Storage;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Infrastructure.Persistence.Converters;

namespace Rasid.Infrastructure.Persistence;

public sealed class AppDbContext : DbContext, IAppDbContext
{
    public AppDbContext(DbContextOptions<AppDbContext> options)
        : base(options)
    {
    }

    public DbSet<User> Users => Set<User>();

    public DbSet<RefreshToken> RefreshTokens => Set<RefreshToken>();

    public DbSet<AuditLog> AuditLogs => Set<AuditLog>();

    public DbSet<Scan> Scans => Set<Scan>();

    public DbSet<ScanResult> ScanResults => Set<ScanResult>();

    public DbSet<Evidence> Evidence => Set<Evidence>();

    public DbSet<ScanJob> ScanJobs => Set<ScanJob>();

    public DbSet<Report> Reports => Set<Report>();

    public DbSet<ReviewDecision> ReviewDecisions => Set<ReviewDecision>();

    public DbSet<TrendIngestionLedger> TrendIngestionLedger => Set<TrendIngestionLedger>();

    public DbSet<ScanTrendFact> ScanTrendFacts => Set<ScanTrendFact>();

    public DbSet<TrendDailyCategoryCount> TrendDailyCategoryCounts => Set<TrendDailyCategoryCount>();

    public DbSet<TrendDailyDomainCount> TrendDailyDomainCounts => Set<TrendDailyDomainCount>();

    public DbSet<ModelQualityReport> ModelQualityReports => Set<ModelQualityReport>();

    public DbSet<Alert> Alerts => Set<Alert>();

    public DbSet<Device> Devices => Set<Device>();

    public Task<IDbContextTransaction> BeginTransactionAsync(CancellationToken cancellationToken = default) =>
        Database.BeginTransactionAsync(cancellationToken);

    public Task<IDbContextTransaction> BeginTransactionAsync(
        IsolationLevel isolationLevel,
        CancellationToken cancellationToken = default) =>
        Database.BeginTransactionAsync(isolationLevel, cancellationToken);

    // Covers DateTime and DateTime?.
    protected override void ConfigureConventions(ModelConfigurationBuilder configurationBuilder) =>
        configurationBuilder.Properties<DateTime>().HaveConversion<UtcDateTimeConverter>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.ApplyConfigurationsFromAssembly(typeof(AppDbContext).Assembly);
    }
}
