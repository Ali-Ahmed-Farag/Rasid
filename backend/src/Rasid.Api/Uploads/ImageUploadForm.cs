using Microsoft.AspNetCore.Http.Features;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Localization;

namespace Rasid.Api.Uploads;

/// <summary>
/// Reads the multipart body of POST /api/scans/image: exactly one part, a file named "file".
/// The form is buffered in memory (bounded by the 11 MiB limit), so the image never touches a disk
/// outside RASID_TEMP_DIR.
/// </summary>
public static class ImageUploadForm
{
    public const string FieldName = "file";

    private const string MultipartMediaType = "multipart/form-data";

    public static async Task<IFormFile> ReadSingleFileAsync(HttpRequest request, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(request);

        if (request.ContentType?.StartsWith(MultipartMediaType, StringComparison.OrdinalIgnoreCase) != true)
        {
            throw new AppException(ErrorCodes.UnsupportedMediaType, Messages.Get(ErrorCodes.UnsupportedMediaType));
        }

        var form = await ReadFormAsync(request, cancellationToken);
        var file = form.Files.GetFile(FieldName);

        if (file is null)
        {
            throw Invalid(MessageKeys.Validation.ScanContentRequired);
        }

        // ملف واحد بس، ومفيش أي حقول تانية.
        if (form.Files.Count != 1 || form.Count != 0)
        {
            throw Invalid(MessageKeys.Validation.InvalidValue);
        }

        return file;
    }

    private static async Task<IFormCollection> ReadFormAsync(HttpRequest request, CancellationToken cancellationToken)
    {
        var feature = new FormFeature(request, new FormOptions
        {
            MemoryBufferThreshold = (int)RequestBodyLimits.ImageBytes,
        });

        try
        {
            return await feature.ReadFormAsync(cancellationToken);
        }
        catch (InvalidDataException)
        {
            throw Invalid(MessageKeys.Validation.InvalidValue);
        }
        catch (IOException ex) when (ex is not BadHttpRequestException)
        {
            // multipart مقطوع أو من غير أي part. الـ BadHttpRequestException (413) بيعدّي للـ middleware.
            throw Invalid(MessageKeys.Validation.InvalidValue);
        }
    }

    private static ValidationFailedException Invalid(string messageKey) =>
        new(FieldName, Messages.Get(messageKey));
}
