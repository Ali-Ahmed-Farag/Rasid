using Rasid.Application.DTOs.Ai;

namespace Rasid.Application.Interfaces;

/// <summary>
/// إكمال الفحص أو فشله في معاملة واحدة (Spec 6.3). بيرجّع false (من غير أي كتابة) لو الفحص اتلغى
/// أو اتحذف أو الـ lease اتنقل لـ Worker تاني أو الفحص خلص قبل كده.
/// </summary>
public interface IScanCompletionService
{
    Task<bool> CompleteAsync(Guid scanId, string workerId, ValidatedAiResult result, CancellationToken cancellationToken = default);

    Task<bool> FailAsync(Guid scanId, string workerId, string errorCode, CancellationToken cancellationToken = default);
}