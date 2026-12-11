using Rasid.Application.DTOs.Ai;

namespace Rasid.Application.Interfaces;

/// <summary>
/// البوابة لـ rasid-ai. أي فشل بيترمي كـ AiCallException(code, retryable). الصور (AnalyzeImageAsync) بتتضاف في G4.
/// </summary>
public interface IAiGateway
{
    Task<AiAnalysisResult> AnalyzeTextAsync(string content, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default);

    Task<AiAnalysisResult> AnalyzeLinkAsync(string url, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default);

    Task<AiHealthDto> GetHealthAsync(CancellationToken cancellationToken = default);
}