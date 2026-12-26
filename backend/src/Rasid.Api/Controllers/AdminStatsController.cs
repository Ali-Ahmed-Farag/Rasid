using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Trends;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/admin/stats")]
[Produces("application/json")]
public sealed class AdminStatsController : ControllerBase
{
    private readonly ITrendStatsService _trends;

    public AdminStatsController(ITrendStatsService trends)
    {
        _trends = trends;
    }

    /// <summary>Scan trends between two UTC days, both included (the last 30 days by default).</summary>
    [HttpGet("trends")]
    [Authorize(Policy = Permissions.ReviewerArea)]
    [ProducesResponseType(typeof(TrendsReportDto), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    public async Task<IActionResult> Trends(
        [FromQuery] DateOnly? from = null,
        [FromQuery] DateOnly? to = null,
        CancellationToken cancellationToken = default)
    {
        return Ok(await _trends.GetAsync(from, to, cancellationToken));
    }
}
