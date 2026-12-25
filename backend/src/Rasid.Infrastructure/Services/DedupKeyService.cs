using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.Options;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;

namespace Rasid.Infrastructure.Services;

/// <summary>
/// HMAC-SHA-256 over "version:scanId" (scanId in "D" format, D33), lowercase hex. No logger on purpose.
/// </summary>
public sealed class DedupKeyService : IDedupKeyService
{
    private readonly TrendOptions _options;

    public DedupKeyService(IOptions<TrendOptions> options)
    {
        _options = options.Value;
    }

    public DedupKey Compute(Guid scanId) => Compute(_options.HmacCurrent, scanId);

    public IReadOnlyList<DedupKey> ComputeAll(Guid scanId)
    {
        // Fails here too when the current key is missing, instead of looking up old versions only.
        var current = Compute(scanId);

        return _options.HmacKeys.Keys
            .Where(version => version != current.KeyVersion)
            .Order(StringComparer.Ordinal)
            .Select(version => Compute(version, scanId))
            .Prepend(current)
            .ToArray();
    }

    private DedupKey Compute(string version, Guid scanId)
    {
        // D35: outside Production the API starts without keys, and nothing is written here.
        if (_options.GetError() is { } error)
        {
            throw new InvalidOperationException(error);
        }

        var secret = _options.HmacKeys[version];
        var hash = HMACSHA256.HashData(
            Encoding.UTF8.GetBytes(secret),
            Encoding.UTF8.GetBytes($"{version}:{scanId:D}"));

        return new DedupKey(version, Convert.ToHexString(hash).ToLowerInvariant());
    }
}
