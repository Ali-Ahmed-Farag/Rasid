using System.Data;
using System.Data.Common;
using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Admin;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Application.Services;

/// <summary>Admin user list and role changes. No logger, so emails are never written to logs (BD-84).</summary>
public sealed class UserAdminService : IUserAdminService
{
    private readonly IAppDbContext _db;
    private readonly ICurrentUser _currentUser;
    private readonly IClock _clock;
    private readonly IAuditLogger _audit;
    private readonly IValidator<ChangeRoleRequest> _roleValidator;
    private readonly IValidator<PageQuery> _pageValidator;

    public UserAdminService(
        IAppDbContext db,
        ICurrentUser currentUser,
        IClock clock,
        IAuditLogger audit,
        IValidator<ChangeRoleRequest> roleValidator,
        IValidator<PageQuery> pageValidator)
    {
        _db = db;
        _currentUser = currentUser;
        _clock = clock;
        _audit = audit;
        _roleValidator = roleValidator;
        _pageValidator = pageValidator;
    }

    public async Task<PagedResult<UserAdminSummaryDto>> ListAsync(
        UserRole? role,
        PageQuery query,
        CancellationToken cancellationToken = default)
    {
        _pageValidator.EnsureValid(query);

        // Model binding accepts any number, so undefined values are rejected here.
        if (role is { } value && !Enum.IsDefined(value))
        {
            throw new ValidationFailedException("role", Messages.Get(MessageKeys.Validation.RoleInvalid));
        }

        var users = _db.Users.AsNoTracking();

        if (role is not null)
        {
            users = users.Where(x => x.Role == role);
        }

        var total = await users.CountAsync(cancellationToken);

        var items = await users
            .OrderByDescending(x => x.CreatedAt)
            .ThenBy(x => x.Id)
            .Skip((query.Page - 1) * query.PageSize)
            .Take(query.PageSize)
            .Select(x => new UserAdminSummaryDto(x.Id, x.Email, x.Role, x.Status, x.CreatedAt))
            .ToListAsync(cancellationToken);

        return new PagedResult<UserAdminSummaryDto>(items, query.Page, query.PageSize, total);
    }

    public async Task<RoleChangedDto> ChangeRoleAsync(
        Guid id,
        ChangeRoleRequest request,
        CancellationToken cancellationToken = default)
    {
        _roleValidator.EnsureValid(request);

        var actorId = _currentUser.UserId
            ?? throw new UnauthorizedException(Messages.Get(ErrorCodes.Unauthorized));

        if (id == actorId)
        {
            throw new ConflictException(Messages.Get(MessageKeys.Users.OwnRole));
        }

        var role = request.Role!.Value;

        // D53: only a change that can remove an admin needs Serializable. This depends on the requested
        // role, not on a value read outside the transaction.
        var isolation = role == UserRole.Admin ? IsolationLevel.ReadCommitted : IsolationLevel.Serializable;

        try
        {
            return await ChangeOnceAsync(actorId, id, role, isolation, cancellationToken);
        }
        catch (Exception exception) when (IsRetryable(exception))
        {
            // Rolled back (for example as a deadlock victim): read everything again and retry once.
            _db.ChangeTracker.Clear();

            return await ChangeOnceAsync(actorId, id, role, isolation, cancellationToken);
        }
    }

    private async Task<RoleChangedDto> ChangeOnceAsync(
        Guid actorId,
        Guid id,
        UserRole role,
        IsolationLevel isolation,
        CancellationToken cancellationToken)
    {
        await using var transaction = await _db.BeginTransactionAsync(isolation, cancellationToken);

        var user = await _db.Users.FirstOrDefaultAsync(x => x.Id == id, cancellationToken)
            ?? throw new NotFoundException();

        // Checked before the actor, so the loser of two admins demoting each other gets 409.
        if (user.Role == UserRole.Admin
            && role != UserRole.Admin
            && !await _db.Users.AnyAsync(
                x => x.Id != id && x.Role == UserRole.Admin && x.Status == UserStatus.Active,
                cancellationToken))
        {
            throw new ConflictException(Messages.Get(MessageKeys.Users.LastAdminDemotion));
        }

        // The actor may have lost the role since the request was authorized.
        if (!await _db.Users.AnyAsync(
                x => x.Id == actorId && x.Role == UserRole.Admin && x.Status == UserStatus.Active,
                cancellationToken))
        {
            throw new ForbiddenException();
        }

        if (user.Role == role)
        {
            return new RoleChangedDto(user.Id, user.Role, user.UpdatedAt ?? user.CreatedAt);
        }

        var now = _clock.UtcNow;
        user.ChangeRole(role, now);

        // Saves the new role and the audit row together.
        await _audit.LogAsync(actorId, AuditActions.RoleChange, nameof(User), user.Id.ToString(), cancellationToken);
        await transaction.CommitAsync(cancellationToken);

        return new RoleChangedDto(user.Id, role, now);
    }

    // EF wraps transient errors, such as a deadlock, in InvalidOperationException.
    private static bool IsRetryable(Exception exception) =>
        exception is DbUpdateException
            or InvalidOperationException { InnerException: DbUpdateException or DbException };
}
