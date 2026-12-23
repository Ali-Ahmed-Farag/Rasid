using Rasid.Application.Common;
using Rasid.Application.DTOs.Reports;
using Rasid.Domain.Enums;

namespace Rasid.Application.Interfaces;

public interface IReportReviewService
{
    /// <summary>A null status means PendingReview. Oldest first.</summary>
    Task<PagedResult<AdminReportSummaryDto>> ListAsync(
        ReportStatus? status,
        PageQuery query,
        CancellationToken cancellationToken = default);

    Task<AdminReportDetailDto> GetAsync(Guid id, CancellationToken cancellationToken = default);

    Task<AdminReportDetailDto> ReviewAsync(
        Guid id,
        ReviewReportRequest request,
        CancellationToken cancellationToken = default);
}
