using System.Diagnostics;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Localization;

namespace Rasid.Api.Middleware;

/// <summary>
/// بيحوّل أي Exception لجسم العقد { code, message, details?, traceId? } (مش ProblemDetails).
/// أخطاء 5xx ما بتكشفش تفاصيل: الرسالة عامة والتفاصيل في اللوج الداخلي بس.
/// الرسالة العامة بلغة الـ request (D1/D2)، والـ code ثابت.
/// </summary>
public sealed class ExceptionHandlingMiddleware
{
    private static readonly JsonSerializerOptions JsonOptions = new(JsonSerializerDefaults.Web)
    {
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
    };

    private readonly RequestDelegate _next;
    private readonly ILogger<ExceptionHandlingMiddleware> _logger;

    public ExceptionHandlingMiddleware(RequestDelegate next, ILogger<ExceptionHandlingMiddleware> logger)
    {
        _next = next;
        _logger = logger;
    }

    public async Task InvokeAsync(HttpContext context)
    {
        try
        {
            await _next(context);
        }
        catch (OperationCanceledException) when (context.RequestAborted.IsCancellationRequested)
        {
            // العميل قفل الاتصال: مفيش حد يستنى رد.
            if (!context.Response.HasStarted)
            {
                context.Response.StatusCode = 499;
            }
        }
        catch (Exception ex)
        {
            await HandleAsync(context, ex);
        }
    }

    private async Task HandleAsync(HttpContext context, Exception ex)
    {
        var traceId = Activity.Current?.Id ?? context.TraceIdentifier;
        var (status, body) = Map(ex, traceId);

        if (status >= StatusCodes.Status500InternalServerError)
        {
            _logger.LogError(ex, "Request failed {ErrorCode} {Status} traceId={TraceId}", body.Code, status, traceId);
        }
        else
        {
            // بدون الرسالة عمدًا: ممكن تحتوي محتوى من المستخدم.
            _logger.LogInformation("Request rejected {ErrorCode} {Status} traceId={TraceId}", body.Code, status, traceId);
        }

        if (context.Response.HasStarted)
        {
            _logger.LogWarning("Response already started, aborting connection traceId={TraceId}", traceId);
            context.Abort();
            return;
        }

        context.Response.StatusCode = status;
        context.Response.ContentType = "application/json; charset=utf-8";

        if (ex is RateLimitedException { RetryAfterSeconds: { } retryAfter })
        {
            context.Response.Headers.RetryAfter = retryAfter.ToString(System.Globalization.CultureInfo.InvariantCulture);
        }

        await context.Response.WriteAsync(JsonSerializer.Serialize(body, JsonOptions));
    }

    private static (int Status, ApiError Body) Map(Exception ex, string traceId)
    {
        var internalMessage = Messages.Get(ErrorCodes.InternalError);

        // الـ server بيرمي ده لما body من غير Content-Length يعدّي الحد.
        if (ex is BadHttpRequestException { StatusCode: StatusCodes.Status413PayloadTooLarge })
        {
            return (
                StatusCodes.Status413PayloadTooLarge,
                new ApiError(ErrorCodes.FileTooLarge, Messages.Get(ErrorCodes.FileTooLarge), null, traceId));
        }

        if (ex is AppException app)
        {
            var status = ErrorHttpMapping.StatusFor(app.Code);
            var details = (app as ValidationFailedException)?.Details;

            // 500 من AppException: الرسالة ممكن تكون داخلية، فنرجّع العامة.
            var message = status == StatusCodes.Status500InternalServerError ? internalMessage : app.Message;
            var code = status == StatusCodes.Status500InternalServerError ? ErrorCodes.InternalError : app.Code;

            return (status, new ApiError(code, message, details, traceId));
        }

        return (
            StatusCodes.Status500InternalServerError,
            new ApiError(ErrorCodes.InternalError, internalMessage, null, traceId));
    }
}
