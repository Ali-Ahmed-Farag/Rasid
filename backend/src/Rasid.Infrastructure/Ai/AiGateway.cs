using System.Net;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Ai;
using Rasid.Application.DTOs.Images;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;

namespace Rasid.Infrastructure.Ai;

/// <summary>
/// البوابة لـ rasid-ai (Spec 10). كل فشل بيتحول لـ AiCallException(code, retryable) حسب جدول 10.4.
/// ممنوع: أي scanId أو userId في الطلب، وأي محتوى أو مفتاح في رسائل الأخطاء أو اللوج.
/// </summary>
public sealed class AiGateway : IAiGateway
{
    private static readonly TimeSpan HealthTimeout = TimeSpan.FromSeconds(5);

    private readonly HttpClient _http;
    private readonly AiOptions _options;
    private readonly ILogger<AiGateway> _logger;

    public AiGateway(HttpClient http, IOptions<AiOptions> options, ILogger<AiGateway> logger)
    {
        _http = http;
        _options = options.Value;
        _logger = logger;
    }

    public async Task<AiAnalysisResult> AnalyzeTextAsync(string content, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default)
    {
        var json = JsonSerializer.Serialize(new AiTextRequest(content), AiJson.Options);
        var text = await SendAsync(HttpMethod.Post, "v1/analyze/text", JsonBody(json), requestId, timeout, cancellationToken);

        return ParseAnalysis(text);
    }

    public async Task<AiAnalysisResult> AnalyzeLinkAsync(string url, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default)
    {
        var json = JsonSerializer.Serialize(new AiLinkRequest(url), AiJson.Options);
        var text = await SendAsync(HttpMethod.Post, "v1/analyze/link", JsonBody(json), requestId, timeout, cancellationToken);

        return ParseAnalysis(text);
    }

    public async Task<AiAnalysisResult> AnalyzeImageAsync(Stream image, string contentType, Guid requestId, TimeSpan timeout, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(image);

        // اسم ثابت حسب النوع: لا اسم المستخدم ولا اسم الملف المؤقت بيروحوا للـ AI.
        var fileName = FileNameFor(contentType);

        var file = new StreamContent(image);
        file.Headers.ContentType = new MediaTypeHeaderValue(contentType);
        file.Headers.ContentDisposition = new ContentDispositionHeaderValue("form-data")
        {
            Name = "\"file\"",
            FileName = $"\"{fileName}\"",
        };

        var form = new MultipartFormDataContent { file };
        var text = await SendAsync(HttpMethod.Post, "v1/analyze/image", form, requestId, timeout, cancellationToken);

        return ParseAnalysis(text);
    }

    public async Task<AiHealthDto> GetHealthAsync(CancellationToken cancellationToken = default)
    {
        var text = await SendAsync(HttpMethod.Get, "v1/health", null, Guid.NewGuid(), HealthTimeout, cancellationToken);

        try
        {
            return JsonSerializer.Deserialize<AiHealthDto>(text, AiJson.Options)
                ?? throw new AiCallException(ErrorCodes.AiUnavailable, true, "rasid-ai returned an empty health response.");
        }
        catch (JsonException ex)
        {
            throw new AiCallException(ErrorCodes.AiUnavailable, true, "rasid-ai returned an invalid health response.", ex);
        }
    }

    private static AiAnalysisResult ParseAnalysis(string text)
    {
        try
        {
            return JsonSerializer.Deserialize<AiAnalysisResult>(text, AiJson.Options)
                ?? throw Fail(ErrorCodes.InternalError, false, "rasid-ai returned an empty response.");
        }
        catch (JsonException ex)
        {
            throw new AiCallException(ErrorCodes.InternalError, false, "rasid-ai returned a malformed response.", ex);
        }
    }

    private static StringContent JsonBody(string json) => new(json, Encoding.UTF8, "application/json");

    private static string FileNameFor(string contentType)
    {
        if (contentType == ImageFormat.Jpeg.ToContentType())
        {
            return "image.jpg";
        }

        if (contentType == ImageFormat.Png.ToContentType())
        {
            return "image.png";
        }

        if (contentType == ImageFormat.WebP.ToContentType())
        {
            return "image.webp";
        }

        throw Fail(ErrorCodes.InternalError, false, "Unsupported image content type for the AI call.");
    }

    private async Task<string> SendAsync(
        HttpMethod method,
        string path,
        HttpContent? body,
        Guid requestId,
        TimeSpan timeout,
        CancellationToken cancellationToken)
    {
        // الطلب بيقفل الـ body معاه؛ الـ using ده عشان حالات الرفض المبكر.
        using var content = body;

        if (string.IsNullOrWhiteSpace(_options.ServiceKey))
        {
            throw Fail(ErrorCodes.InternalError, false, "The AI service key is not configured.");
        }

        if (timeout <= TimeSpan.Zero)
        {
            throw Fail(ErrorCodes.AiTimeout, false, "No time left for the AI call.");
        }

        using var timeoutCts = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        timeoutCts.CancelAfter(timeout);

        using var request = new HttpRequestMessage(method, path);
        request.Headers.TryAddWithoutValidation("X-Service-Key", _options.ServiceKey);
        request.Headers.TryAddWithoutValidation("X-Request-Id", requestId.ToString());
        request.Headers.TryAddWithoutValidation("Accept", "application/json");

        request.Content = content;

        try
        {
            using var response = await _http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, timeoutCts.Token);

            if (response.StatusCode == HttpStatusCode.OK)
            {
                return await response.Content.ReadAsStringAsync(timeoutCts.Token);
            }

            throw await MapFailureAsync(response, timeoutCts.Token);
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            // الطلب انتهت مهلته (مش المتصل اللي لغاه).
            throw Fail(ErrorCodes.AiTimeout, false, "The AI call timed out.");
        }
        catch (HttpRequestException ex)
        {
            throw new AiCallException(ErrorCodes.AiUnavailable, true, "Could not reach rasid-ai.", ex);
        }
    }

    private async Task<AiCallException> MapFailureAsync(HttpResponseMessage response, CancellationToken cancellationToken)
    {
        var status = (int)response.StatusCode;

        switch (status)
        {
            case 401:
                _logger.LogError("rasid-ai rejected the service key (check RASID_AI_SERVICE_KEY). {errorCode}", ErrorCodes.InternalError);
                return Fail(ErrorCodes.InternalError, false, "rasid-ai rejected the service key.");

            case 413:
                return Fail(ErrorCodes.FileTooLarge, false, "rasid-ai rejected the payload size (413).");

            case 415:
                return Fail(ErrorCodes.UnsupportedMediaType, false, "rasid-ai rejected the media type (415).");

            case 422:
                return Fail(await ReadUnprocessableCodeAsync(response, cancellationToken), false, "rasid-ai returned 422.");

            case 429:
            case 503:
                return Fail(ErrorCodes.AiUnavailable, true, $"rasid-ai is unavailable ({status}).");

            case 504:
                return Fail(ErrorCodes.AiTimeout, false, "rasid-ai timed out (504).");

            default:
                // 400 وكل الباقي (500 وغيره): خطأ عندنا أو غير متوقع.
                return Fail(ErrorCodes.InternalError, false, $"rasid-ai returned HTTP {status}.");
        }
    }

    private static async Task<string> ReadUnprocessableCodeAsync(HttpResponseMessage response, CancellationToken cancellationToken)
    {
        try
        {
            var body = await response.Content.ReadAsStringAsync(cancellationToken);
            var error = JsonSerializer.Deserialize<AiErrorBody>(body, AiJson.Options);

            return error?.Code switch
            {
                ErrorCodes.PiiScrubFailed => ErrorCodes.PiiScrubFailed,
                ErrorCodes.ImageUnsupported => ErrorCodes.ImageUnsupported,
                _ => ErrorCodes.InternalError,
            };
        }
        catch (JsonException)
        {
            return ErrorCodes.InternalError;
        }
    }

    private static AiCallException Fail(string code, bool retryable, string message) => new(code, retryable, message);
}
