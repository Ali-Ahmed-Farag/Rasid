using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Api.Extensions;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Reports;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/reports")]
[Produces("application/json")]
[Authorize(Policy = Permissions.OwnResources)]
public sealed class ReportsController : ControllerBase
{
    private readonly IReportService _reports;

    public ReportsController(IReportService reports)
    {
        _reports = reports;
    }

    /// <summary>Reports a completed scan or a direct text. The text is scrubbed before it is saved.</summary>
    [HttpPost]
    [RateLimit(RateLimitKind.Report)]
    [ProducesResponseType(typeof(ReportCreatedDto), StatusCodes.Status201Created)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status404NotFound)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status409Conflict)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status422UnprocessableEntity)]
    public async Task<IActionResult> Create([FromBody] CreateReportRequest request, CancellationToken cancellationToken)
    {
        var created = await _reports.CreateAsync(request, cancellationToken);

        return StatusCode(StatusCodes.Status201Created, created);
    }

    /// <summary>Returns the current user's reports, newest first. Ingested reports are not listed.</summary>
    [HttpGet("mine")]
    [ProducesResponseType(typeof(PagedResult<ReportSummaryDto>), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    public async Task<IActionResult> ListMine(
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = PageQuery.DefaultPageSize,
        CancellationToken cancellationToken = default)
    {
        return Ok(await _reports.ListMineAsync(new PageQuery(page, pageSize), cancellationToken));
    }
}
