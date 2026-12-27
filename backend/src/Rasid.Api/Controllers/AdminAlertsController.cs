using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Alerts;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/admin/alerts")]
[Produces("application/json")]
[Authorize(Policy = Permissions.ReviewerArea)]
public sealed class AdminAlertsController : ControllerBase
{
    private readonly IAlertService _alerts;

    public AdminAlertsController(IAlertService alerts)
    {
        _alerts = alerts;
    }

    /// <summary>Creates an alert. Dates need "Z" or an offset.</summary>
    [HttpPost]
    [ProducesResponseType(typeof(AlertDetailDto), StatusCodes.Status201Created)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    public async Task<IActionResult> Create(
        [FromBody] CreateAlertRequest request,
        CancellationToken cancellationToken)
    {
        var alert = await _alerts.CreateAsync(request, cancellationToken);

        return StatusCode(StatusCodes.Status201Created, alert);
    }

    /// <summary>Soft deletes an alert (CHG-02).</summary>
    [HttpDelete("{id:guid}")]
    [ProducesResponseType(StatusCodes.Status204NoContent)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status404NotFound)]
    public async Task<IActionResult> Delete(Guid id, CancellationToken cancellationToken)
    {
        await _alerts.DeleteAsync(id, cancellationToken);

        return NoContent();
    }
}
