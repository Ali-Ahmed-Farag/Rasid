namespace Rasid.Domain.Entities;

/// <summary>Proof that a scan was already counted, with no user and no scan id (BD-50).</summary>
public class TrendIngestionLedger
{
    public const int MaxKeyVersionLength = 10;

    public const int DedupKeyLength = 64;

    private TrendIngestionLedger()
    {
        // For EF Core.
    }

    public long Id { get; private set; }

    public string KeyVersion { get; private set; } = string.Empty;

    public string DedupKey { get; private set; } = string.Empty;

    public DateTime CommittedAt { get; private set; }

    public static TrendIngestionLedger Create(string keyVersion, string dedupKey, DateTime now)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(keyVersion);
        ArgumentNullException.ThrowIfNull(dedupKey);

        if (keyVersion.Length > MaxKeyVersionLength)
        {
            throw new ArgumentException($"KeyVersion is at most {MaxKeyVersionLength} characters.", nameof(keyVersion));
        }

        if (dedupKey.Length != DedupKeyLength)
        {
            throw new ArgumentException($"DedupKey is {DedupKeyLength} hex characters.", nameof(dedupKey));
        }

        return new TrendIngestionLedger { KeyVersion = keyVersion, DedupKey = dedupKey, CommittedAt = now };
    }
}
