using Rasid.Application.DTOs.Ai;
using Rasid.Domain.Enums;

namespace Rasid.Application.Interfaces;

public interface IAiResultValidator
{
    /// <summary>يتحقق من الرد ويحوّله لأنواع الـ Domain. أي مخالفة: AiCallException(internal_error، retryable=false).</summary>
    ValidatedAiResult Validate(AiAnalysisResult? result, InputType inputType);
}