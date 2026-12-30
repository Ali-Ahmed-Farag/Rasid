using System.Net;
using System.Threading.RateLimiting;
using Microsoft.AspNetCore.HttpOverrides;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.Extensions.Options;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Options;
using Rasid.Application.Security;

namespace Rasid.Api.Extensions;

public enum RateLimitKind
{
    TextScan,
    ImageScan,
    Login,
    Register,
    Refresh,
    Report,
    PublicAlerts,
}

/// <summary>Marks an endpoint (or a controller) with the limit that applies to it.</summary>
[AttributeUsage(AttributeTargets.Class | AttributeTargets.Method)]
public sealed class RateLimitAttribute(RateLimitKind kind) : Attribute
{
    public RateLimitKind Kind { get; } = kind;
}

/// <summary>
/// Fixed-window limits kept in memory (D55): the counters reset when the process restarts.
/// A global chained limiter is used because scans have more than one window.
/// </summary>
public static class RateLimitingExtensions
{
    private const string KnownNetworksKey = "ForwardedHeaders:KnownNetworks";

    public static IServiceCollection AddRasidRateLimiting(this IServiceCollection services)
    {
        services.AddOptions<RateLimitOptions>()
            .Configure<IConfiguration>((options, configuration) =>
                configuration.GetSection(RateLimitOptions.SectionName).Bind(options))
            .Validate(
                options => options is
                {
                    ScansPerMinute: > 0,
                    ScansPerDay: > 0,
                    ImagesPerMinute: > 0,
                    AuthPerMinutePerIp: > 0,
                    RefreshPerMinute: > 0,
                    ReportsPerHour: > 0,
                    AlertsPublicPerMinute: > 0,
                },
                "Every RateLimiting limit must be greater than zero.")
            .ValidateOnStart();

        services.AddRateLimiter(_ => { });

        services.AddOptions<RateLimiterOptions>()
            .Configure<IOptions<RateLimitOptions>>((limiter, options) => Configure(limiter, options.Value));

        return services;
    }

    /// <summary>
    /// X-Forwarded-For is read only when the proxy networks are listed in configuration (D56).
    /// With an empty list the connection address is used.
    /// </summary>
    public static WebApplication UseRasidForwardedHeaders(this WebApplication app)
    {
        var networks = app.Configuration.GetSection(KnownNetworksKey).Get<string[]>() ?? [];
        if (networks.Length == 0)
        {
            return app;
        }

        var options = new ForwardedHeadersOptions
        {
            ForwardedHeaders = ForwardedHeaders.XForwardedFor | ForwardedHeaders.XForwardedProto,
            ForwardLimit = 1,
        };

        options.KnownProxies.Clear();
        options.KnownNetworks.Clear();

        foreach (var network in networks)
        {
            if (!System.Net.IPNetwork.TryParse(network, out var parsed))
            {
                throw new InvalidOperationException($"{KnownNetworksKey} has an invalid CIDR value: {network}");
            }

            options.KnownNetworks.Add(
                new Microsoft.AspNetCore.HttpOverrides.IPNetwork(parsed.BaseAddress, parsed.PrefixLength));
        }

        app.UseForwardedHeaders(options);

        return app;
    }

    private static void Configure(RateLimiterOptions limiter, RateLimitOptions options)
    {
        limiter.RejectionStatusCode = StatusCodes.Status429TooManyRequests;

        // The order matters: a rejected request must not use up the limits that come after.
        limiter.GlobalLimiter = PartitionedRateLimiter.CreateChained(
            Create(context => options.Enabled && KindOf(context) == RateLimitKind.ImageScan
                ? Window($"image-minute:{UserKey(context)}", options.ImagesPerMinute, TimeSpan.FromMinutes(1))
                : Unlimited()),
            Create(context => options.Enabled && IsScan(context)
                ? Window($"scan-minute:{UserKey(context)}", options.ScansPerMinute, TimeSpan.FromMinutes(1))
                : Unlimited()),
            Create(context => options.Enabled && IsScan(context)
                ? Window($"scan-day:{UserKey(context)}", options.ScansPerDay, TimeSpan.FromDays(1))
                : Unlimited()),
            Create(context => options.Enabled ? SingleWindow(context, options) : Unlimited()));

        // ExceptionHandlingMiddleware writes the error body and Retry-After.
        limiter.OnRejected = (rejected, _) =>
        {
            int? seconds = rejected.Lease.TryGetMetadata(MetadataName.RetryAfter, out var retryAfter)
                ? (int)Math.Ceiling(retryAfter.TotalSeconds)
                : null;

            throw new RateLimitedException(seconds);
        };
    }

    private static PartitionedRateLimiter<HttpContext> Create(
        Func<HttpContext, RateLimitPartition<string>> partitioner) =>
        PartitionedRateLimiter.Create(partitioner);

    private static RateLimitPartition<string> SingleWindow(HttpContext context, RateLimitOptions options) =>
        KindOf(context) switch
        {
            RateLimitKind.Login =>
                Window($"login:{IpKey(context)}", options.AuthPerMinutePerIp, TimeSpan.FromMinutes(1)),
            RateLimitKind.Register =>
                Window($"register:{IpKey(context)}", options.AuthPerMinutePerIp, TimeSpan.FromMinutes(1)),
            RateLimitKind.Refresh =>
                Window($"refresh:{IpKey(context)}", options.RefreshPerMinute, TimeSpan.FromMinutes(1)),
            RateLimitKind.Report =>
                Window($"report:{UserKey(context)}", options.ReportsPerHour, TimeSpan.FromHours(1)),
            RateLimitKind.PublicAlerts =>
                Window($"alerts:{IpKey(context)}", options.AlertsPublicPerMinute, TimeSpan.FromMinutes(1)),
            _ => Unlimited(),
        };

    private static RateLimitKind? KindOf(HttpContext context) =>
        context.GetEndpoint()?.Metadata.GetMetadata<RateLimitAttribute>()?.Kind;

    private static bool IsScan(HttpContext context) =>
        KindOf(context) is RateLimitKind.TextScan or RateLimitKind.ImageScan;

    // Authorization runs first, so user-limited endpoints always have the claim.
    private static string UserKey(HttpContext context) =>
        context.User.FindFirst(TokenClaims.Subject)?.Value ?? IpKey(context);

    private static string IpKey(HttpContext context)
    {
        IPAddress? address = context.Connection.RemoteIpAddress;
        if (address is { IsIPv4MappedToIPv6: true })
        {
            address = address.MapToIPv4();
        }

        return address?.ToString() ?? "unknown";
    }

    private static RateLimitPartition<string> Window(string key, int permits, TimeSpan window) =>
        RateLimitPartition.GetFixedWindowLimiter(key, _ => new FixedWindowRateLimiterOptions
        {
            PermitLimit = permits,
            Window = window,
            QueueLimit = 0,
        });

    private static RateLimitPartition<string> Unlimited() => RateLimitPartition.GetNoLimiter("unlimited");
}
