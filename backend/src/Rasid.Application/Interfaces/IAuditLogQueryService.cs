using Rasid.Application.Common;
using Rasid.Application.DTOs.Admin;

namespace Rasid.Application.Interfaces;

public interface IAuditLogQueryService
{
    Task<PagedResult<AuditLogItem>> ListAsync(
        AuditLogFilter filter,
        PageQuery query,
        CancellationToken cancellationToken = default);
}
