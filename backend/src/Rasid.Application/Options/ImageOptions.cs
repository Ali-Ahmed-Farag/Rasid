namespace Rasid.Application.Options;

/// <summary>Limits and storage settings for image scans (G4).</summary>
public sealed class ImageOptions
{
    public const string SectionName = "Image";

    public const long DefaultMaxBytes = 10L * 1024 * 1024;

    /// <summary>Maximum accepted file size in bytes (413 file_too_large above it).</summary>
    public long MaxBytes { get; set; } = DefaultMaxBytes;

    /// <summary>Maximum width or height in pixels.</summary>
    public int MaxDimension { get; set; } = 4096;

    /// <summary>Maximum width * height.</summary>
    public long MaxPixels { get; set; } = 16_000_000;

    /// <summary>Upper bound of header bytes the inspector may read before giving up (corrupt file).</summary>
    public int MaxHeaderBytes { get; set; } = 1024 * 1024;

    /// <summary>Temp directory for uploaded images (RASID_TEMP_DIR). Empty = a "rasid-tmp" folder under the OS temp path.</summary>
    public string? TempDir { get; set; }
}
