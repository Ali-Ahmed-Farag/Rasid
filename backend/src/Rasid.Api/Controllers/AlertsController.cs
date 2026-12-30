using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Api.Extensions;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Alerts;
using Rasid.Application.Interfaces;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/alerts")]
[Produces("application/json")]
[AllowAnonymous]
[RateLimit(RateLimitKind.PublicAlerts)]
public sealed class AlertsController : ControllerBase
{
    private readonly IAlertService _alerts;

    public AlertsController(IAlertService alerts)
    {
        _alerts = alerts;
    }

    /// <summary>Active alerts, latest start first.</summary>
    [HttpGet]
    [ProducesResponseType(typeof(PagedResult<AlertSummaryDto>), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    public async Task<IActionResult> List(
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = PageQuery.DefaultPageSize,
        CancellationToken cancellationToken = default)
    {
        return Ok(await _alerts.ListActiveAsync(new PageQuery(page, pageSize), cancellationToken));
    }

    /// <summary>One alert that has started, even if it ended.</summary>
    [HttpGet("{id:guid}")]
    [ProducesResponseType(typeof(AlertDetailDto), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status404NotFound)]
    public async Task<IActionResult> Get(Guid id, CancellationToken cancellationToken)
    {
        return Ok(await _alerts.GetAsync(id, cancellationToken));
    }
}
