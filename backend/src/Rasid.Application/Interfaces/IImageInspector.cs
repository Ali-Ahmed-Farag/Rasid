using Rasid.Application.DTOs.Images;

namespace Rasid.Application.Interfaces;

/// <summary>
/// Validates an uploaded image by its size, magic bytes and header only (never decodes pixels).
/// The inspector reads from the current position of the stream and does not rewind or dispose it.
/// </summary>
public interface IImageInspector
{
    /// <param name="content">Readable stream positioned at the start of the file.</param>
    /// <param name="length">Total file length in bytes as reported by the upload.</param>
    /// <param name="contentType">Declared Content-Type of the part (must match the magic bytes).</param>
    /// <param name="fileName">Original file name; only its extension is looked at, it is never stored or logged.</param>
    Task<ImageInspectionResult> InspectAsync(
        Stream content,
        long length,
        string? contentType,
        string? fileName,
        CancellationToken cancellationToken);
}
