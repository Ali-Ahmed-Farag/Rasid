using System.Data;
using System.Data.Common;
using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Users;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Application.Validators;
using Rasid.Domain.Enums;

namespace Rasid.Application.Services;

/// <summary>
/// Deletes the current account and everything that was not ingested, in one transaction.
/// Ingested reports have no user any more, so they are never touched. Audit rows stay.
/// Intentionally has no logger so user content is never written to logs (BD-84).
/// </summary>
public sealed class UserDataDeletionService : IUserDataDeletionService
{
    private readonly IAppDbContext _db;
    private readonly ICurrentUser _currentUser;
    private readonly IClock _clock;
    private readonly ITempFileStore _tempFiles;
    private readonly IAuditLogger _audit;
    private readonly IValidator<DeleteMyDataRequest> _validator;

    public UserDataDeletionService(
        IAppDbContext db,
        ICurrentUser currentUser,
        IClock clock,
        ITempFileStore tempFiles,
        IAuditLogger audit,
        IValidator<DeleteMyDataRequest> validator)
    {
        _db = db;
        _currentUser = currentUser;
        _clock = clock;
        _tempFiles = tempFiles;
        _audit = audit;
        _validator = validator;
    }

    public async Task<DeleteMyDataResponse> DeleteAsync(
        DeleteMyDataRequest request,
        CancellationToken cancellationToken = default)
    {
        _validator.EnsureValid(request);

        var userId = _currentUser.UserId ?? throw Unauthorized();

        // D31: only an admin deletion needs Serializable, so other users take no range locks.
        var isAdmin = await _db.Users.AnyAsync(
            x => x.Id == userId && x.Role == UserRole.Admin,
            cancellationToken);
        var isolation = isAdmin ? IsolationLevel.Serializable : IsolationLevel.ReadCommitted;

        var response = await DeleteWithRetryAsync(userId, isolation, cancellationToken);

        if (response is not null)
        {
            return response;
        }

        // The user became an admin after the check above: start again with Serializable.
        _db.ChangeTracker.Clear();

        return (await DeleteWithRetryAsync(userId, IsolationLevel.Serializable, cancellationToken))!;
    }

    private async Task<DeleteMyDataResponse?> DeleteWithRetryAsync(
        Guid userId,
        IsolationLevel isolation,
        CancellationToken cancellationToken)
    {
        try
        {
            return await DeleteOnceAsync(userId, isolation, cancellationToken);
        }
        catch (Exception exception) when (IsRetryable(exception))
        {
            // Something changed meanwhile (an outcome, a token rotation, a new report): the transaction
            // was rolled back, so read everything again and retry once.
            _db.ChangeTracker.Clear();

            return await DeleteOnceAsync(userId, isolation, cancellationToken);
        }
    }

    // Null means nothing was changed, because this user needs a Serializable transaction.
    private async Task<DeleteMyDataResponse?> DeleteOnceAsync(
        Guid userId,
        IsolationLevel isolation,
        CancellationToken cancellationToken)
    {
        await using var transaction = await _db.BeginTransactionAsync(isolation, cancellationToken);

        var user = await _db.Users.FirstOrDefaultAsync(x => x.Id == userId, cancellationToken)
            ?? throw Unauthorized();

        if (user.Role == UserRole.Admin && isolation != IsolationLevel.Serializable)
        {
            return null;
        }

        if (user.Role == UserRole.Admin
            && !await _db.Users.AnyAsync(
                x => x.Id != userId && x.Role == UserRole.Admin && x.Status == UserStatus.Active,
                cancellationToken))
        {
            throw new ConflictException(Messages.Get(MessageKeys.Users.LastAdmin));
        }

        var now = _clock.UtcNow;

        // Removing a scan also removes its result, evidence and job, which cancels a running one.
        var scans = await _db.Scans
            .Include(x => x.Job)
            .Where(x => x.UserId == userId)
            .ToListAsync(cancellationToken);

        var fileRefs = scans
            .SelectMany(x => new[] { x.TempFileRef, x.Job?.TempFileRef })
            .OfType<string>()
            .Distinct(StringComparer.Ordinal)
            .ToArray();

        var reports = await _db.Reports
            .Where(x => x.UserId == userId && x.IngestionState != IngestionState.Ingested)
            .ToListAsync(cancellationToken);

        var tokens = await _db.RefreshTokens
            .Where(x => x.UserId == userId)
            .ToListAsync(cancellationToken);

        var sessions = tokens.Where(x => x.IsActive(now)).Select(x => x.SessionId).Distinct().Count();

        var devices = await _db.Devices
            .Where(x => x.UserId == userId)
            .ToListAsync(cancellationToken);

        _db.Devices.RemoveRange(devices);
        _db.Reports.RemoveRange(reports);
        _db.Scans.RemoveRange(scans);
        _db.RefreshTokens.RemoveRange(tokens);
        _db.Users.Remove(user);

        // Saves the deletions and the audit row together.
        await _audit.LogAsync(userId, AuditActions.UserDeleteData, cancellationToken: cancellationToken);
        await transaction.CommitAsync(cancellationToken);

        // Only after the commit, so a rollback never leaves a scan without its file.
        foreach (var fileRef in fileRefs)
        {
            await _tempFiles.DeleteAsync(fileRef, CancellationToken.None);
        }

        return new DeleteMyDataResponse(
            true,
            new DeletedCountsDto(scans.Count, reports.Count, devices.Count, sessions));
    }

    // EF wraps transient errors, such as a deadlock (D31), in InvalidOperationException.
    private static bool IsRetryable(Exception exception) =>
        exception is DbUpdateException
            or InvalidOperationException { InnerException: DbUpdateException or DbException };

    private static UnauthorizedException Unauthorized() => new(Messages.Get(ErrorCodes.Unauthorized));
}
