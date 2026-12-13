using Rasid.Application.DTOs.Ai;

namespace Rasid.Application.Interfaces;

/// <summary>
/// البوابة لـ rasid-ai. أي فشل بيترمي كـ AiCallException(code, retryable).
/// </summary>
public interface IAiGateway
{
    Task<AiAnalysisResult> AnalyzeTextAsync(string content, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default);

    Task<AiAnalysisResult> AnalyzeLinkAsync(string url, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default);

    /// <summary>POST /v1/analyze/image كـ multipart بحقل file واحد. البوابة بتقفل الـ stream بعد النداء.</summary>
    Task<AiAnalysisResult> AnalyzeImageAsync(Stream image, string contentType, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default);

    Task<AiHealthDto> GetHealthAsync(CancellationToken cancellationToken = default);
}
