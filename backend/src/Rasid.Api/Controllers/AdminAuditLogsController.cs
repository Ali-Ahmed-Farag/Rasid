using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Admin;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/admin/audit-logs")]
[Produces("application/json")]
[Authorize(Policy = Permissions.AdminArea)]
public sealed class AdminAuditLogsController : ControllerBase
{
    private readonly IAuditLogQueryService _auditLogs;

    public AdminAuditLogsController(IAuditLogQueryService auditLogs)
    {
        _auditLogs = auditLogs;
    }

    /// <summary>Lists audit logs, newest first. The dates are UTC days, both included.</summary>
    [HttpGet]
    [ProducesResponseType(typeof(PagedResult<AuditLogItem>), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    public async Task<IActionResult> List(
        [FromQuery] string? action = null,
        [FromQuery] DateOnly? from = null,
        [FromQuery] DateOnly? to = null,
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = PageQuery.DefaultPageSize,
        CancellationToken cancellationToken = default)
    {
        var filter = new AuditLogFilter(action, from, to);

        return Ok(await _auditLogs.ListAsync(filter, new PageQuery(page, pageSize), cancellationToken));
    }
}
