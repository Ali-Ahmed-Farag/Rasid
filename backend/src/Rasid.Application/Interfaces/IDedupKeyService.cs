namespace Rasid.Application.Interfaces;

/// <summary>Anonymous keys that let a scan be counted in the trends exactly once (BD-50).</summary>
public interface IDedupKeyService
{
    /// <summary>The key of the current version, the one to store.</summary>
    DedupKey Compute(Guid scanId);

    /// <summary>One key per retained version (current included), the ones to look up.</summary>
    IReadOnlyList<DedupKey> ComputeAll(Guid scanId);
}

public sealed record DedupKey(string KeyVersion, string Hash);
