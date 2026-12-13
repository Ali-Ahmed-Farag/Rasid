namespace Rasid.Application.DTOs.Images;

/// <summary>
/// An uploaded image as the Application layer sees it (no ASP.NET types). Content must be seekable and is
/// owned by the caller. FileName is only used for its extension; it is never stored or logged.
/// </summary>
public sealed record ImageUpload(Stream Content, long Length, string? ContentType, string? FileName);
