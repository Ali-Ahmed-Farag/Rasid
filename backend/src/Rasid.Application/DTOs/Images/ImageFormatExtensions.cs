namespace Rasid.Application.DTOs.Images;

public static class ImageFormatExtensions
{
    public static string ToContentType(this ImageFormat format) => format switch
    {
        ImageFormat.Jpeg => "image/jpeg",
        ImageFormat.Png => "image/png",
        ImageFormat.WebP => "image/webp",
        _ => throw new ArgumentOutOfRangeException(nameof(format), format, "Unknown image format."),
    };

    /// <summary>True when the extension (with or without the dot, any case) belongs to the format.</summary>
    public static bool MatchesExtension(this ImageFormat format, string? extension)
    {
        if (string.IsNullOrWhiteSpace(extension))
        {
            return false;
        }

        var ext = extension.Trim().TrimStart('.').ToLowerInvariant();

        return format switch
        {
            ImageFormat.Jpeg => ext is "jpg" or "jpeg",
            ImageFormat.Png => ext == "png",
            ImageFormat.WebP => ext == "webp",
            _ => false,
        };
    }

    /// <summary>النوع من الـ magic bytes (أول 12 بايت). للملفات اللي عدّت الفحص قبل كده.</summary>
    public static ImageFormat DetectFromHeader(ReadOnlySpan<byte> header)
    {
        if (header.Length >= 3 && header[0] == 0xFF && header[1] == 0xD8 && header[2] == 0xFF)
        {
            return ImageFormat.Jpeg;
        }

        if (header.StartsWith(new byte[] { 0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A }))
        {
            return ImageFormat.Png;
        }

        if (header.Length >= 12 && header[..4].SequenceEqual("RIFF"u8) && header.Slice(8, 4).SequenceEqual("WEBP"u8))
        {
            return ImageFormat.WebP;
        }

        return ImageFormat.Unknown;
    }
}
