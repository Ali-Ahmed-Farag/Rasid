using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Authentication;
using Microsoft.Extensions.Options;
using Rasid.Api.Middleware;
using Rasid.Application.Common;
using Rasid.Application.Interfaces;
using Rasid.Application.Localization;
using Rasid.Application.Options;

namespace Rasid.Api.Security;

/// <summary>
/// Authenticates /internal/* with the X-Service-Key header. Fails closed when the key is not configured or
/// equals the AI key. The key is compared in constant time and never logged or stored.
/// </summary>
public sealed class ServiceKeyAuthHandler : AuthenticationHandler<AuthenticationSchemeOptions>
{
    public const string SchemeName = "ServiceKey";
    public const string HeaderName = "X-Service-Key";

    private readonly InternalAuthOptions _internal;
    private readonly AiOptions _ai;
    private readonly ServiceKeyFailureThrottle _throttle;
    private readonly IAuditLogger _audit;

    public ServiceKeyAuthHandler(
        IOptionsMonitor<AuthenticationSchemeOptions> options,
        ILoggerFactory logger,
        UrlEncoder encoder,
        IOptions<InternalAuthOptions> internalOptions,
        IOptions<AiOptions> aiOptions,
        ServiceKeyFailureThrottle throttle,
        IAuditLogger audit)
        : base(options, logger, encoder)
    {
        _internal = internalOptions.Value;
        _ai = aiOptions.Value;
        _throttle = throttle;
        _audit = audit;
    }

    protected override Task<AuthenticateResult> HandleAuthenticateAsync()
    {
        var provided = Request.Headers[HeaderName].ToString();

        if (provided.Length == 0)
        {
            return Task.FromResult(AuthenticateResult.NoResult());
        }

        if (!Matches(provided))
        {
            return Task.FromResult(AuthenticateResult.Fail("Invalid service key."));
        }

        var identity = new ClaimsIdentity(SchemeName);
        var ticket = new AuthenticationTicket(new ClaimsPrincipal(identity), SchemeName);

        return Task.FromResult(AuthenticateResult.Success(ticket));
    }

    protected override async Task HandleChallengeAsync(AuthenticationProperties properties)
    {
        var source = Context.Connection.RemoteIpAddress?.ToString() ?? "unknown";

        if (_throttle.TryAcquire(source))
        {
            await _audit.LogAsync(Guid.Empty, AuditActions.ServiceKeyFailed, "internal");
        }

        await ApiErrorResponse.WriteAsync(
            Context,
            StatusCodes.Status401Unauthorized,
            ErrorCodes.Unauthorized,
            Messages.Get(ErrorCodes.Unauthorized));
    }

    private bool Matches(string provided)
    {
        var expected = _internal.ServiceKey;

        if (string.IsNullOrWhiteSpace(expected) || string.Equals(expected, _ai.ServiceKey, StringComparison.Ordinal))
        {
            return false;
        }

        // Hashing gives equal lengths, so the comparison time says nothing about the key.
        return CryptographicOperations.FixedTimeEquals(
            SHA256.HashData(Encoding.UTF8.GetBytes(provided)),
            SHA256.HashData(Encoding.UTF8.GetBytes(expected)));
    }
}
