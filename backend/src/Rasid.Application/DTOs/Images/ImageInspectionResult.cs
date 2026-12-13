namespace Rasid.Application.DTOs.Images;

/// <summary>
/// Outcome of a header-only image inspection. On rejection ErrorCode is one of
/// ErrorCodes.FileTooLarge (413), UnsupportedMediaType (415) or ImageUnsupported (422).
/// </summary>
public sealed record ImageInspectionResult(
    bool IsValid,
    string? ErrorCode,
    ImageFormat Format,
    int Width,
    int Height)
{
    public static ImageInspectionResult Valid(ImageFormat format, int width, int height) =>
        new(true, null, format, width, height);

    public static ImageInspectionResult Rejected(string errorCode, ImageFormat format = ImageFormat.Unknown) =>
        new(false, errorCode, format, 0, 0);
}
