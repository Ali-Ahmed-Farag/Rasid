using Microsoft.Extensions.Options;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Ai;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Domain.Enums;

namespace Rasid.Application.Services;

/// <summary>
/// منطق معالجة الفحص (Spec 10.2 وBD-12 وBD-13). مفيش logger عمدًا (ما نسجلش أي محتوى).
/// مهلة النداء = min(مهلة الـ AI، المتبقي حتى الـ deadline − ثانيتين). الـ retry مرة واحدة،
/// على الأخطاء القابلة للإعادة بس، وبشرط المتبقي ≥ 10 ثواني.
/// </summary>
public sealed class ScanProcessor : IScanProcessor
{
    private static readonly TimeSpan DeadlineReserve = TimeSpan.FromSeconds(2);

    private static readonly TimeSpan MinRemainingForRetry = TimeSpan.FromSeconds(10);

    private readonly IAiGateway _gateway;
    private readonly IAiResultValidator _validator;
    private readonly IScanCompletionService _completion;
    private readonly IScanJobClaimer _claimer;
    private readonly IClock _clock;
    private readonly ScanOptions _scanOptions;
    private readonly AiOptions _aiOptions;

    public ScanProcessor(
        IAiGateway gateway,
        IAiResultValidator validator,
        IScanCompletionService completion,
        IScanJobClaimer claimer,
        IClock clock,
        IOptions<ScanOptions> scanOptions,
        IOptions<AiOptions> aiOptions)
    {
        _gateway = gateway;
        _validator = validator;
        _completion = completion;
        _claimer = claimer;
        _clock = clock;
        _scanOptions = scanOptions.Value;
        _aiOptions = aiOptions.Value;
    }

    public async Task ProcessAsync(ClaimedJob job, string workerId, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(job);
        ArgumentException.ThrowIfNullOrWhiteSpace(workerId);

        // الصور في G4.
        if (job.InputType == InputType.Image || string.IsNullOrWhiteSpace(job.Content))
        {
            await FailAsync(job, workerId, ErrorCodes.InternalError, cancellationToken);
            return;
        }

        var timeout = TimeSpan.FromSeconds(_aiOptions.TimeoutTextSeconds);
        var budget = job.DeadlineAt - _clock.UtcNow - DeadlineReserve;

        if (budget < timeout)
        {
            timeout = budget;
        }

        if (timeout <= TimeSpan.Zero)
        {
            await FailAsync(job, workerId, ErrorCodes.AiTimeout, cancellationToken);
            return;
        }

        AiAnalysisResult raw;

        try
        {
            // GUID جديد لكل محاولة (BD-21). ممنوع أي scanId أو userId.
            var requestId = Guid.NewGuid();

            raw = job.InputType == InputType.Link
                ? await _gateway.AnalyzeLinkAsync(job.Content, requestId, timeout, cancellationToken)
                : await _gateway.AnalyzeTextAsync(job.Content, requestId, timeout, cancellationToken);
        }
        catch (AiCallException ex)
        {
            await HandleAiFailureAsync(job, workerId, ex, cancellationToken);
            return;
        }
        catch (OperationCanceledException)
        {
            throw;
        }
        catch (Exception)
        {
            await FailAsync(job, workerId, ErrorCodes.InternalError, cancellationToken);
            return;
        }

        ValidatedAiResult validated;

        try
        {
            validated = _validator.Validate(raw, job.InputType);
        }
        catch (AiCallException ex)
        {
            // رد غلط = internal_error بدون retry (BD-24).
            await FailAsync(job, workerId, ex.Code, cancellationToken);
            return;
        }

        // false = اتلغى/اتحذف/الـ lease اتنقل: النتيجة بتتجاهل.
        await _completion.CompleteAsync(job.ScanId, workerId, validated, cancellationToken);
    }

    private async Task HandleAiFailureAsync(ClaimedJob job, string workerId, AiCallException ex, CancellationToken cancellationToken)
    {
        var remaining = job.DeadlineAt - _clock.UtcNow;

        var canRetry = ex.Retryable
            && job.AttemptCount < _scanOptions.MaxAttempts
            && remaining >= MinRemainingForRetry;

        if (canRetry)
        {
            await _claimer.ScheduleRetryAsync(
                job.JobId,
                workerId,
                TimeSpan.FromSeconds(_scanOptions.RetryBackoffSeconds),
                ex.Code,
                cancellationToken);

            return;
        }

        await FailAsync(job, workerId, ex.Code, cancellationToken);
    }

    private Task FailAsync(ClaimedJob job, string workerId, string errorCode, CancellationToken cancellationToken) =>
        _completion.FailAsync(job.ScanId, workerId, errorCode, cancellationToken);
}