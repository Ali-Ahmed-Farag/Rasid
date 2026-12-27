using System.Data;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.ChangeTracking;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Storage;
using Rasid.Domain.Entities;

namespace Rasid.Application.Interfaces;

/// <summary>
/// Service gateway to the database (no repositories). Raw SQL lives in Infrastructure only (BD-09).
/// </summary>
public interface IAppDbContext
{
    DbSet<User> Users { get; }

    DbSet<RefreshToken> RefreshTokens { get; }

    DbSet<AuditLog> AuditLogs { get; }

    DbSet<Scan> Scans { get; }

    DbSet<ScanResult> ScanResults { get; }

    DbSet<Evidence> Evidence { get; }

    DbSet<ScanJob> ScanJobs { get; }

    DbSet<Report> Reports { get; }

    DbSet<ReviewDecision> ReviewDecisions { get; }

    DbSet<TrendIngestionLedger> TrendIngestionLedger { get; }

    DbSet<ScanTrendFact> ScanTrendFacts { get; }

    DbSet<TrendDailyCategoryCount> TrendDailyCategoryCounts { get; }

    DbSet<TrendDailyDomainCount> TrendDailyDomainCounts { get; }

    DbSet<ModelQualityReport> ModelQualityReports { get; }

    DbSet<Alert> Alerts { get; }

    DbSet<Device> Devices { get; }

    DatabaseFacade Database { get; }

    /// <summary>Used to clear the tracker after DbUpdateConcurrencyException.</summary>
    ChangeTracker ChangeTracker { get; }

    Task<int> SaveChangesAsync(CancellationToken cancellationToken = default);

    Task<IDbContextTransaction> BeginTransactionAsync(CancellationToken cancellationToken = default);

    Task<IDbContextTransaction> BeginTransactionAsync(
        IsolationLevel isolationLevel,
        CancellationToken cancellationToken = default);
}
