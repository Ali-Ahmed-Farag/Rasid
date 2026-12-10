using Rasid.Application.Common;
using Rasid.Application.DTOs.Scans;

namespace Rasid.Application.Interfaces;

public interface IScanService
{
    Task<ScanAcceptedDto> CreateAsync(CreateScanRequest request, CancellationToken cancellationToken = default);

    Task<ScanResultDto> GetAsync(Guid id, CancellationToken cancellationToken = default);

    Task<PagedResult<ScanSummaryDto>> ListAsync(PageQuery query, CancellationToken cancellationToken = default);

    Task DeleteAsync(Guid id, CancellationToken cancellationToken = default);

    Task<ScanResultDto> CancelAsync(Guid id, CancellationToken cancellationToken = default);
}