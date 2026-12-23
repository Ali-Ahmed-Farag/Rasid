using Rasid.Application.Common;
using Rasid.Application.DTOs.Reports;

namespace Rasid.Application.Interfaces;

public interface IReportService
{
    Task<ReportCreatedDto> CreateAsync(CreateReportRequest request, CancellationToken cancellationToken = default);

    Task<PagedResult<ReportSummaryDto>> ListMineAsync(PageQuery query, CancellationToken cancellationToken = default);
}
