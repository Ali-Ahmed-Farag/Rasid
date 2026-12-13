using Microsoft.Extensions.Options;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Ai;
using Rasid.Application.DTOs.Images;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Domain.Enums;

namespace Rasid.Application.Services;

/// <summary>
/// منطق معالجة الفحص (Spec 10.2 وBD-12 وBD-13). مفيش logger عمدًا (ما نسجلش أي محتوى).
/// مهلة النداء = min(مهلة الـ AI، المتبقي حتى الـ deadline − ثانيتين). الـ retry مرة واحدة،
/// على الأخطاء القابلة للإعادة بس، وبشرط المتبقي ≥ 10 ثواني (30 للصور).
/// </summary>
public sealed class ScanProcessor : IScanProcessor
{
    private static readonly TimeSpan DeadlineReserve = TimeSpan.FromSeconds(2);

    private static readonly TimeSpan MinRemainingForRetry = TimeSpan.FromSeconds(10);

    private static readonly TimeSpan MinRemainingForImageRetry = TimeSpan.FromSeconds(30);

    private const int ImageHeaderLength = 12;

    private readonly IAiGateway _gateway;
    private readonly IAiResultValidator _validator;
    private readonly IScanCompletionService _completion;
    private readonly IScanJobClaimer _claimer;
    private readonly IClock _clock;
    private readonly ScanOptions _scanOptions;
    private readonly AiOptions _aiOptions;
    private readonly ITempFileStore _tempFiles;

    public ScanProcessor(
        IAiGateway gateway,
        IAiResultValidator validator,
        IScanCompletionService completion,
        IScanJobClaimer claimer,
        IClock clock,
        IOptions<ScanOptions> scanOptions,
        IOptions<AiOptions> aiOptions,
        ITempFileStore tempFiles)
    {
        _gateway = gateway;
        _validator = validator;
        _completion = completion;
        _claimer = claimer;
        _clock = clock;
        _scanOptions = scanOptions.Value;
        _aiOptions = aiOptions.Value;
        _tempFiles = tempFiles;
    }

    public async Task ProcessAsync(ClaimedJob job, string workerId, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(job);
        ArgumentException.ThrowIfNullOrWhiteSpace(workerId);

        var isImage = job.InputType == InputType.Image;
        var input = isImage ? job.TempFileRef : job.Content;

        if (string.IsNullOrWhiteSpace(input))
        {
            await FailAsync(job, workerId, ErrorCodes.InternalError, cancellationToken);
            return;
        }

        var timeout = TimeSpan.FromSeconds(isImage ? _aiOptions.TimeoutImageSeconds : _aiOptions.TimeoutTextSeconds);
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

            raw = job.InputType switch
            {
                InputType.Image => await AnalyzeImageAsync(input, requestId, timeout, cancellationToken),
                InputType.Link => await _gateway.AnalyzeLinkAsync(input, requestId, timeout, cancellationToken),
                _ => await _gateway.AnalyzeTextAsync(input, requestId, timeout, cancellationToken),
            };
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

    // ملف ناقص أو مش مقروء بيرمي، وبيتحول فوق لـ internal_error من غير retry.
    private async Task<AiAnalysisResult> AnalyzeImageAsync(
        string fileRef,
        Guid requestId,
        TimeSpan timeout,
        CancellationToken cancellationToken)
    {
        await using var image = _tempFiles.OpenRead(fileRef);

        var header = new byte[ImageHeaderLength];
        var read = await image.ReadAtLeastAsync(header, header.Length, throwOnEndOfStream: false, cancellationToken);
        var contentType = ImageFormatExtensions.DetectFromHeader(header.AsSpan(0, read)).ToContentType();
        image.Position = 0;

        return await _gateway.AnalyzeImageAsync(image, contentType, requestId, timeout, cancellationToken);
    }

    private async Task HandleAiFailureAsync(ClaimedJob job, string workerId, AiCallException ex, CancellationToken cancellationToken)
    {
        var remaining = job.DeadlineAt - _clock.UtcNow;

        var canRetry = ex.Retryable
            && job.AttemptCount < _scanOptions.MaxAttempts
            && remaining >= (job.InputType == InputType.Image ? MinRemainingForImageRetry : MinRemainingForRetry);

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
