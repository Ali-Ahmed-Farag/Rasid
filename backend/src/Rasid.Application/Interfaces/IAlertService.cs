using Rasid.Application.Common;
using Rasid.Application.DTOs.Alerts;

namespace Rasid.Application.Interfaces;

public interface IAlertService
{
    Task<PagedResult<AlertSummaryDto>> ListActiveAsync(PageQuery query, CancellationToken cancellationToken = default);

    Task<AlertDetailDto> GetAsync(Guid id, CancellationToken cancellationToken = default);

    Task<AlertDetailDto> CreateAsync(CreateAlertRequest request, CancellationToken cancellationToken = default);

    Task DeleteAsync(Guid id, CancellationToken cancellationToken = default);
}
