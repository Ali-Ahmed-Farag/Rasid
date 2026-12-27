using System.Text.Json;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Application.Common;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/admin/model-quality")]
[Produces("application/json")]
[Authorize(Policy = Permissions.AdminArea)]
public sealed class AdminModelQualityController : ControllerBase
{
    private readonly IModelQualityService _quality;

    public AdminModelQualityController(IModelQualityService quality)
    {
        _quality = quality;
    }

    /// <summary>Publishes an evaluation report that follows ai/contracts (CHG-01).</summary>
    [HttpPost]
    [ProducesResponseType(typeof(JsonElement), StatusCodes.Status201Created)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status409Conflict)]
    public async Task<IActionResult> Publish([FromBody] JsonElement report, CancellationToken cancellationToken)
    {
        var published = await _quality.PublishAsync(report, cancellationToken);

        return StatusCode(StatusCodes.Status201Created, published);
    }
}
