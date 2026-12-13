using Rasid.Application.Common;
using Rasid.Application.DTOs.Images;
using Rasid.Application.DTOs.Scans;

namespace Rasid.Application.Interfaces;

public interface IScanService
{
    Task<ScanAcceptedDto> CreateAsync(CreateScanRequest request, CancellationToken cancellationToken = default);

    /// <summary>يفحص الصورة، يحفظها مؤقتًا، وينشئ Scan وJob. الرفض (413/415/422) من غير أي كتابة.</summary>
    Task<ScanAcceptedDto> CreateImageAsync(ImageUpload upload, CancellationToken cancellationToken = default);

    Task<ScanResultDto> GetAsync(Guid id, CancellationToken cancellationToken = default);

    Task<PagedResult<ScanSummaryDto>> ListAsync(PageQuery query, CancellationToken cancellationToken = default);

    Task DeleteAsync(Guid id, CancellationToken cancellationToken = default);

    Task<ScanResultDto> CancelAsync(Guid id, CancellationToken cancellationToken = default);
}
