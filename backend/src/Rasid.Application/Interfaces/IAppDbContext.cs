using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.ChangeTracking;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Storage;
using Rasid.Domain.Entities;

namespace Rasid.Application.Interfaces;

/// <summary>
/// بوابة الخدمات للـ DB (بدون Repositories). الـ raw SQL مكانه Infrastructure بس (BD-09).
/// الجداول الباقية بتتضاف لما كياناتها تتبني في المجموعات الجاية.
/// </summary>
public interface IAppDbContext
{
    DbSet<User> Users { get; }

    DbSet<RefreshToken> RefreshTokens { get; }

    DbSet<AuditLog> AuditLogs { get; }

    DatabaseFacade Database { get; }

    /// <summary>بنحتاجه عشان نفضّي الـ tracker بعد DbUpdateConcurrencyException.</summary>
    ChangeTracker ChangeTracker { get; }

    Task<int> SaveChangesAsync(CancellationToken cancellationToken = default);

    Task<IDbContextTransaction> BeginTransactionAsync(CancellationToken cancellationToken = default);
}
