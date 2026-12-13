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
}
