using System.Globalization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Api.Security;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Internal;
using Rasid.Application.Interfaces;
using Rasid.Application.Services;

namespace Rasid.Api.Controllers;

/// <summary>Service-to-service routes for rasid-pipelines. Documented in the internal Swagger only.</summary>
[ApiController]
[Route("internal/reports")]
[Produces("application/json")]
[Authorize(AuthenticationSchemes = ServiceKeyAuthHandler.SchemeName)]
public sealed class InternalReportsController : ControllerBase
{
    private readonly IInternalReportsService _reports;

    public InternalReportsController(IInternalReportsService reports)
    {
        _reports = reports;
    }

    /// <summary>Accepted reports waiting for ingestion, FIFO. X-Pending-Count is what remains after them.</summary>
    [HttpGet("accepted")]
    [ProducesResponseType(typeof(IReadOnlyList<AcceptedReportDto>), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    public async Task<IActionResult> GetAccepted(
        [FromQuery] int limit = InternalReportsService.DefaultLimit,
        CancellationToken cancellationToken = default)
    {
        var result = await _reports.GetAcceptedAsync(limit, cancellationToken);

        Response.Headers["X-Pending-Count"] = result.PendingCount.ToString(CultureInfo.InvariantCulture);

        return Ok(result.Items);
    }

    /// <summary>Records Ingested (removes the link to the user) or Discarded (deletes the report).</summary>
    [HttpPost("{id:guid}/outcome")]
    [ProducesResponseType(StatusCodes.Status204NoContent)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status404NotFound)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status409Conflict)]
    public async Task<IActionResult> SetOutcome(
        Guid id,
        [FromBody] ReportOutcomeRequest request,
        CancellationToken cancellationToken)
    {
        await _reports.SetOutcomeAsync(id, request, cancellationToken);

        return NoContent();
    }
}
