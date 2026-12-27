using Rasid.Application.DTOs.Devices;

namespace Rasid.Application.Interfaces;

public interface IDeviceService
{
    Task<DeviceCreatedDto> RegisterAsync(RegisterDeviceRequest request, CancellationToken cancellationToken = default);
}
