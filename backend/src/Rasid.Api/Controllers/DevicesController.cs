using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Devices;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/devices")]
[Produces("application/json")]
[Authorize(Policy = Permissions.OwnResources)]
public sealed class DevicesController : ControllerBase
{
    private readonly IDeviceService _devices;

    public DevicesController(IDeviceService devices)
    {
        _devices = devices;
    }

    /// <summary>Registers a push token. A token used by another user moves to this one.</summary>
    [HttpPost]
    [ProducesResponseType(typeof(DeviceCreatedDto), StatusCodes.Status201Created)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    public async Task<IActionResult> Register(
        [FromBody] RegisterDeviceRequest request,
        CancellationToken cancellationToken)
    {
        var device = await _devices.RegisterAsync(request, cancellationToken);

        return StatusCode(StatusCodes.Status201Created, device);
    }
}
