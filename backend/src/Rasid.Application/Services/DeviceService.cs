using FluentValidation;
using Microsoft.EntityFrameworkCore;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Devices;
using Rasid.Application.Interfaces;
using Rasid.Application.Validators;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Application.Services;

/// <summary>Device registration. No logger, so push tokens are never written to logs.</summary>
public sealed class DeviceService : IDeviceService
{
    private readonly IAppDbContext _db;
    private readonly ICurrentUser _currentUser;
    private readonly IClock _clock;
    private readonly IValidator<RegisterDeviceRequest> _validator;

    public DeviceService(
        IAppDbContext db,
        ICurrentUser currentUser,
        IClock clock,
        IValidator<RegisterDeviceRequest> validator)
    {
        _db = db;
        _currentUser = currentUser;
        _clock = clock;
        _validator = validator;
    }

    public async Task<DeviceCreatedDto> RegisterAsync(
        RegisterDeviceRequest request,
        CancellationToken cancellationToken = default)
    {
        var userId = _currentUser.UserId ?? throw new ForbiddenException();
        _validator.EnsureValid(request);

        try
        {
            return await SaveAsync(userId, request.Token!, cancellationToken);
        }
        catch (DbUpdateException)
        {
            // The same token was registered or removed at the same moment: read again and retry once.
            _db.ChangeTracker.Clear();

            return await SaveAsync(userId, request.Token!, cancellationToken);
        }
    }

    private async Task<DeviceCreatedDto> SaveAsync(Guid userId, string token, CancellationToken cancellationToken)
    {
        var now = _clock.UtcNow;
        var device = await _db.Devices.FirstOrDefaultAsync(x => x.Token == token, cancellationToken);

        if (device is null)
        {
            device = Device.Create(userId, DevicePlatform.Android, token, now);
            _db.Devices.Add(device);
        }
        else
        {
            device.Register(userId, now);
        }

        await _db.SaveChangesAsync(cancellationToken);

        return new DeviceCreatedDto(device.Id, device.RegisteredAt);
    }
}
