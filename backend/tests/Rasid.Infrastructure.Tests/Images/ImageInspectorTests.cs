using Rasid.Application.Common;
using Rasid.Application.DTOs.Images;
using Rasid.Application.Options;
using Rasid.Infrastructure.Images;

namespace Rasid.Infrastructure.Tests.Images;

public class ImageInspectorTests
{
    private static ImageInspector CreateSut(Action<ImageOptions>? configure = null)
    {
        var options = new ImageOptions();
        configure?.Invoke(options);
        return new ImageInspector(Microsoft.Extensions.Options.Options.Create(options));
    }

    private static Task<ImageInspectionResult> InspectAsync(
        ImageInspector sut,
        byte[] bytes,
        string? contentType,
        string? fileName,
        long? length = null) =>
        sut.InspectAsync(new MemoryStream(bytes), length ?? bytes.Length, contentType, fileName, CancellationToken.None);

    private static Task<ImageInspectionResult> InspectAsync(ImageInspector sut, ImageSample sample) =>
        InspectAsync(sut, sample.Bytes, sample.ContentType, sample.FileName);

    // ---------- valid files ----------

    [Theory]
    [InlineData("png")]
    [InlineData("png-text")]
    [InlineData("jpeg")]
    [InlineData("jpeg-progressive")]
    [InlineData("jpeg-dht")]
    [InlineData("webp-lossy")]
    [InlineData("webp-lossless")]
    [InlineData("webp-extended")]
    public async Task Valid_images_are_accepted_with_format_and_dimensions(string kind)
    {
        var sample = ImageBytes.Make(kind, 321, 123);

        var result = await InspectAsync(CreateSut(), sample);

        result.IsValid.Should().BeTrue();
        result.ErrorCode.Should().BeNull();
        result.Format.Should().Be(sample.Format);
        result.Width.Should().Be(321);
        result.Height.Should().Be(123);
    }

    // ---------- dimension limits ----------

    public static TheoryData<string, int, int, bool> DimensionCases()
    {
        var data = new TheoryData<string, int, int, bool>();

        foreach (var kind in new[] { "png", "jpeg", "webp-lossless", "webp-extended" })
        {
            data.Add(kind, 4096, 1000, true);
            data.Add(kind, 1000, 4096, true);
            data.Add(kind, 4000, 4000, true);   // exactly 16,000,000 pixels
            data.Add(kind, 4097, 10, false);    // side too long
            data.Add(kind, 10, 4097, false);
            data.Add(kind, 4000, 4001, false);  // 16,004,000 pixels
            data.Add(kind, 4096, 4096, false);  // 16,777,216 pixels
        }

        return data;
    }

    [Theory]
    [MemberData(nameof(DimensionCases))]
    public async Task Dimension_and_pixel_limits_are_enforced(string kind, int width, int height, bool accepted)
    {
        var sample = ImageBytes.Make(kind, width, height);

        var result = await InspectAsync(CreateSut(), sample);

        result.IsValid.Should().Be(accepted);
        result.ErrorCode.Should().Be(accepted ? null : ErrorCodes.ImageUnsupported);
    }

    [Fact]
    public async Task A_huge_webp_canvas_is_rejected_from_the_header_alone()
    {
        var bytes = ImageBytes.WebPExtended(100_000, 1, animated: false);

        var result = await InspectAsync(CreateSut(), bytes, "image/webp", "a.webp");

        result.ErrorCode.Should().Be(ErrorCodes.ImageUnsupported);
    }

    // ---------- file size ----------

    [Fact]
    public async Task A_file_over_the_size_limit_is_413_before_anything_is_read()
    {
        var sample = ImageBytes.Make("png");
        var sut = CreateSut();

        var result = await InspectAsync(sut, sample.Bytes, sample.ContentType, sample.FileName, ImageOptions.DefaultMaxBytes + 1);

        result.ErrorCode.Should().Be(ErrorCodes.FileTooLarge);
    }

    [Fact]
    public async Task A_file_exactly_at_the_size_limit_is_accepted()
    {
        var sample = ImageBytes.Make("png");

        var result = await InspectAsync(CreateSut(), sample.Bytes, sample.ContentType, sample.FileName, ImageOptions.DefaultMaxBytes);

        result.IsValid.Should().BeTrue();
    }

    // ---------- magic bytes ----------

    [Fact]
    public async Task Unknown_magic_bytes_are_415_even_with_an_image_content_type()
    {
        var bytes = new byte[] { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14 };

        var result = await InspectAsync(CreateSut(), bytes, "image/png", "a.png");

        result.ErrorCode.Should().Be(ErrorCodes.UnsupportedMediaType);
        result.Format.Should().Be(ImageFormat.Unknown);
    }

    [Fact]
    public async Task An_empty_file_is_415()
    {
        var result = await InspectAsync(CreateSut(), Array.Empty<byte>(), "image/png", "a.png");

        result.ErrorCode.Should().Be(ErrorCodes.UnsupportedMediaType);
    }

    [Fact]
    public async Task A_gif_is_415()
    {
        var gif = System.Text.Encoding.ASCII.GetBytes("GIF89a\x01\x00\x01\x00\x00\x00\x00;");

        var result = await InspectAsync(CreateSut(), gif, "image/gif", "a.gif");

        result.ErrorCode.Should().Be(ErrorCodes.UnsupportedMediaType);
    }

    // ---------- D9: content type and extension must agree with the magic bytes ----------

    [Theory]
    [InlineData("image/jpeg")]
    [InlineData("image/webp")]
    [InlineData("application/octet-stream")]
    [InlineData("text/plain")]
    [InlineData("")]
    [InlineData(null)]
    public async Task A_content_type_that_disagrees_or_is_missing_is_415(string? contentType)
    {
        var sample = ImageBytes.Make("png");

        var result = await InspectAsync(CreateSut(), sample.Bytes, contentType, sample.FileName);

        result.ErrorCode.Should().Be(ErrorCodes.UnsupportedMediaType);
        result.Format.Should().Be(ImageFormat.Png);
    }

    [Theory]
    [InlineData("IMAGE/PNG")]
    [InlineData("image/png; charset=binary")]
    [InlineData("  image/png  ")]
    public async Task Content_type_is_compared_case_insensitively_and_ignores_parameters(string contentType)
    {
        var sample = ImageBytes.Make("png");

        var result = await InspectAsync(CreateSut(), sample.Bytes, contentType, sample.FileName);

        result.IsValid.Should().BeTrue();
    }

    [Theory]
    [InlineData("photo.jpg")]
    [InlineData("photo.webp")]
    [InlineData("photo.exe")]
    [InlineData("photo")]
    [InlineData("")]
    [InlineData(null)]
    public async Task An_extension_that_disagrees_or_is_missing_is_415(string? fileName)
    {
        var sample = ImageBytes.Make("png");

        var result = await InspectAsync(CreateSut(), sample.Bytes, sample.ContentType, fileName);

        result.ErrorCode.Should().Be(ErrorCodes.UnsupportedMediaType);
    }

    [Theory]
    [InlineData("jpeg", "PHOTO.JPG")]
    [InlineData("jpeg", "photo.jpeg")]
    [InlineData("png", "my.holiday.photo.PNG")]
    [InlineData("webp-lossy", "a.WebP")]
    public async Task Extensions_are_case_insensitive_and_jpeg_has_two_spellings(string kind, string fileName)
    {
        var sample = ImageBytes.Make(kind);

        var result = await InspectAsync(CreateSut(), sample.Bytes, sample.ContentType, fileName);

        result.IsValid.Should().BeTrue();
    }

    // ---------- animated ----------

    [Fact]
    public async Task An_animated_png_is_422()
    {
        var bytes = ImageBytes.Png(64, 48, animated: true);

        var result = await InspectAsync(CreateSut(), bytes, "image/png", "a.png");

        result.ErrorCode.Should().Be(ErrorCodes.ImageUnsupported);
        result.Format.Should().Be(ImageFormat.Png);
    }

    [Fact]
    public async Task An_animated_webp_is_422()
    {
        var bytes = ImageBytes.WebPExtended(64, 48, animated: true);

        var result = await InspectAsync(CreateSut(), bytes, "image/webp", "a.webp");

        result.ErrorCode.Should().Be(ErrorCodes.ImageUnsupported);
        result.Format.Should().Be(ImageFormat.WebP);
    }

    // ---------- corrupt / truncated headers ----------

    [Theory]
    [InlineData("png-truncated")]
    [InlineData("png-no-ihdr")]
    [InlineData("png-zero-width")]
    [InlineData("png-header-too-big")]
    [InlineData("jpeg-truncated")]
    [InlineData("jpeg-no-sof")]
    [InlineData("jpeg-zero-height")]
    [InlineData("jpeg-garbage-marker")]
    [InlineData("webp-truncated")]
    [InlineData("webp-unknown-chunk")]
    [InlineData("webp-zero-width")]
    public async Task Corrupt_headers_are_422(string name)
    {
        var sample = ImageBytes.Corrupt(name);

        var result = await InspectAsync(CreateSut(), sample);

        result.IsValid.Should().BeFalse();
        result.ErrorCode.Should().Be(ErrorCodes.ImageUnsupported);
        result.Format.Should().Be(sample.Format);
    }

    // ---------- header only, streaming ----------

    [Theory]
    [InlineData("png")]
    [InlineData("jpeg")]
    [InlineData("webp-lossy")]
    [InlineData("webp-lossless")]
    [InlineData("webp-extended")]
    public async Task Only_the_header_is_read_from_a_non_seekable_stream(string kind)
    {
        var sample = ImageBytes.Make(kind);
        var body = sample.Bytes.Concat(new byte[5 * ImageBytes.OneMegabyte]).ToArray();
        using var stream = new CountingStream(new MemoryStream(body));

        var result = await CreateSut().InspectAsync(stream, body.Length, sample.ContentType, sample.FileName, CancellationToken.None);

        result.IsValid.Should().BeTrue();
        stream.BytesRead.Should().BeLessThan(256);
    }

    [Fact]
    public async Task The_stream_is_left_open_for_the_caller()
    {
        var sample = ImageBytes.Make("png");
        using var stream = new MemoryStream(sample.Bytes);

        await CreateSut().InspectAsync(stream, stream.Length, sample.ContentType, sample.FileName, CancellationToken.None);

        stream.CanRead.Should().BeTrue();
    }

    [Fact]
    public async Task Cancellation_is_honoured()
    {
        var sample = ImageBytes.Make("png");
        using var cts = new CancellationTokenSource();
        await cts.CancelAsync();

        var act = () => CreateSut().InspectAsync(
            new CountingStream(new MemoryStream(sample.Bytes)),
            sample.Bytes.Length,
            sample.ContentType,
            sample.FileName,
            cts.Token);

        await act.Should().ThrowAsync<OperationCanceledException>();
    }
}
