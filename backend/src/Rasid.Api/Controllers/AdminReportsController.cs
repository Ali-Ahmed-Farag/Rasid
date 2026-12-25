using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Reports;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;
using Rasid.Domain.Enums;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/admin/reports")]
[Produces("application/json")]
[Authorize(Policy = Permissions.ReviewerArea)]
public sealed class AdminReportsController : ControllerBase
{
    private readonly IReportReviewService _reviews;

    public AdminReportsController(IReportReviewService reviews)
    {
        _reviews = reviews;
    }

    /// <summary>Lists reports by status (PendingReview by default), oldest first.</summary>
    [HttpGet]
    [ProducesResponseType(typeof(PagedResult<AdminReportSummaryDto>), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    public async Task<IActionResult> List(
        [FromQuery] ReportStatus? status = null,
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = PageQuery.DefaultPageSize,
        CancellationToken cancellationToken = default)
    {
        return Ok(await _reviews.ListAsync(status, new PageQuery(page, pageSize), cancellationToken));
    }

    /// <summary>Returns one report. It never carries a scan id or a user id.</summary>
    [HttpGet("{id:guid}")]
    [ProducesResponseType(typeof(AdminReportDetailDto), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status404NotFound)]
    public async Task<IActionResult> Get(Guid id, CancellationToken cancellationToken)
    {
        return Ok(await _reviews.GetAsync(id, cancellationToken));
    }

    /// <summary>Accepts or rejects a pending report. A report is reviewed only once.</summary>
    [HttpPut("{id:guid}/review")]
    [ProducesResponseType(typeof(AdminReportDetailDto), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status404NotFound)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status409Conflict)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status422UnprocessableEntity)]
    public async Task<IActionResult> Review(
        Guid id,
        [FromBody] ReviewReportRequest request,
        CancellationToken cancellationToken)
    {
        return Ok(await _reviews.ReviewAsync(id, request, cancellationToken));
    }
}
