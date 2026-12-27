using System.Text.Json;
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
    private readonly IModelQualityService _quality;

    public AdminStatsController(ITrendStatsService trends, IModelQualityService quality)
    {
        _trends = trends;
        _quality = quality;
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

    /// <summary>The latest quality report: egy first, then open, or the one asked for (CHG-09).</summary>
    [HttpGet("model-quality")]
    [Authorize(Policy = Permissions.AdminArea)]
    [ProducesResponseType(typeof(JsonElement), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status404NotFound)]
    public async Task<IActionResult> ModelQuality(
        [FromQuery] string? testSet = null,
        CancellationToken cancellationToken = default)
    {
        return Ok(await _quality.GetCurrentAsync(testSet, cancellationToken));
    }
}
