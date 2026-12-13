using Microsoft.AspNetCore.Http.Features;
using Microsoft.AspNetCore.Http.Metadata;
using Rasid.Api.Uploads;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Localization;

namespace Rasid.Api.Middleware;

/// <summary>
/// Enforces the body limit of the matched endpoint (default 64 KiB). A declared Content-Length above it is
/// rejected before reading; chunked bodies are cut by the server through IHttpMaxRequestBodySizeFeature.
/// </summary>
public sealed class RequestBodyLimitMiddleware
{
    private readonly RequestDelegate _next;

    public RequestBodyLimitMiddleware(RequestDelegate next)
    {
        _next = next;
    }

    public Task InvokeAsync(HttpContext context)
    {
        var limit = context.GetEndpoint()?.Metadata.GetMetadata<IRequestSizeLimitMetadata>()?.MaxRequestBodySize
            ?? RequestBodyLimits.DefaultBytes;

        if (context.Request.ContentLength > limit)
        {
            throw new AppException(ErrorCodes.FileTooLarge, Messages.Get(ErrorCodes.FileTooLarge));
        }

        var feature = context.Features.Get<IHttpMaxRequestBodySizeFeature>();
        if (feature is { IsReadOnly: false })
        {
            feature.MaxRequestBodySize = limit;
        }

        return _next(context);
    }
}
