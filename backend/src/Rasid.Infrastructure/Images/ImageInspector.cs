using System.Buffers.Binary;
using Microsoft.Extensions.Options;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Images;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;

namespace Rasid.Infrastructure.Images;

/// <summary>
/// Header-only image validation (BD-41, decision D8): magic bytes plus the PNG IHDR / JPEG SOFn / WebP VP8,VP8L,VP8X
/// headers. Pixels are never decoded. CRCs and the file body are not verified; rasid-ai is the one that decodes.
/// Order of checks: size (413), magic bytes (415), Content-Type and extension (415, decision D9), header (422).
/// </summary>
public sealed class ImageInspector : IImageInspector
{
    private const int MagicLength = 12;

    private readonly ImageOptions _options;

    public ImageInspector(IOptions<ImageOptions> options)
    {
        _options = options.Value;
    }

    public async Task<ImageInspectionResult> InspectAsync(
        Stream content,
        long length,
        string? contentType,
        string? fileName,
        CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(content);

        if (length > _options.MaxBytes)
        {
            return ImageInspectionResult.Rejected(ErrorCodes.FileTooLarge);
        }

        var reader = new HeaderReader(content, Math.Max(_options.MaxHeaderBytes, MagicLength));
        var format = ImageFormat.Unknown;

        try
        {
            var magic = new byte[MagicLength];
            var read = await reader.ReadUpToAsync(magic, cancellationToken);

            format = DetectFormat(magic, read);
            if (format == ImageFormat.Unknown)
            {
                return ImageInspectionResult.Rejected(ErrorCodes.UnsupportedMediaType);
            }

            if (!ContentTypeMatches(format, contentType) || !format.MatchesExtension(Path.GetExtension(fileName)))
            {
                return ImageInspectionResult.Rejected(ErrorCodes.UnsupportedMediaType, format);
            }

            reader.PushBack(magic, read);

            var (width, height) = await ReadDimensionsAsync(format, reader, cancellationToken);

            if (width <= 0
                || height <= 0
                || width > _options.MaxDimension
                || height > _options.MaxDimension
                || (long)width * height > _options.MaxPixels)
            {
                return ImageInspectionResult.Rejected(ErrorCodes.ImageUnsupported, format);
            }

            return ImageInspectionResult.Valid(format, width, height);
        }
        catch (InvalidImageHeaderException)
        {
            return ImageInspectionResult.Rejected(ErrorCodes.ImageUnsupported, format);
        }
    }

    private static Task<(int Width, int Height)> ReadDimensionsAsync(
        ImageFormat format,
        HeaderReader reader,
        CancellationToken ct) => format switch
        {
            ImageFormat.Png => ReadPngAsync(reader, ct),
            ImageFormat.Jpeg => ReadJpegAsync(reader, ct),
            ImageFormat.WebP => ReadWebPAsync(reader, ct),
            _ => throw new ArgumentOutOfRangeException(nameof(format), format, "Unknown image format."),
        };

    private static ImageFormat DetectFormat(byte[] b, int count)
    {
        if (count >= 3 && b[0] == 0xFF && b[1] == 0xD8 && b[2] == 0xFF)
        {
            return ImageFormat.Jpeg;
        }

        if (count >= 8
            && b[0] == 0x89 && b[1] == 0x50 && b[2] == 0x4E && b[3] == 0x47
            && b[4] == 0x0D && b[5] == 0x0A && b[6] == 0x1A && b[7] == 0x0A)
        {
            return ImageFormat.Png;
        }

        if (count >= 12 && FourCc(b, 0, "RIFF") && FourCc(b, 8, "WEBP"))
        {
            return ImageFormat.WebP;
        }

        return ImageFormat.Unknown;
    }

    private static bool ContentTypeMatches(ImageFormat format, string? contentType)
    {
        if (string.IsNullOrWhiteSpace(contentType))
        {
            return false;
        }

        var separator = contentType.IndexOf(';');
        var media = (separator >= 0 ? contentType[..separator] : contentType).Trim();

        return string.Equals(media, format.ToContentType(), StringComparison.OrdinalIgnoreCase);
    }

    // ---------- PNG: IHDR first, stop at IDAT/IEND, acTL means APNG ----------

    private static async Task<(int Width, int Height)> ReadPngAsync(HeaderReader reader, CancellationToken ct)
    {
        await reader.SkipAsync(8, ct);

        var chunk = new byte[8];
        await reader.ReadExactAsync(chunk, ct);

        if (!FourCc(chunk, 4, "IHDR") || BE32(chunk, 0) != 13)
        {
            throw new InvalidImageHeaderException("PNG must start with a 13-byte IHDR chunk.");
        }

        var ihdr = new byte[13];
        await reader.ReadExactAsync(ihdr, ct);

        var width = BE32(ihdr, 0);
        var height = BE32(ihdr, 4);

        if (width == 0 || height == 0 || width > int.MaxValue || height > int.MaxValue)
        {
            throw new InvalidImageHeaderException("PNG dimensions are invalid.");
        }

        await reader.SkipAsync(4, ct); // IHDR CRC

        while (true)
        {
            await reader.ReadExactAsync(chunk, ct);

            if (FourCc(chunk, 4, "acTL"))
            {
                throw new InvalidImageHeaderException("Animated PNG is not supported.");
            }

            if (FourCc(chunk, 4, "IDAT") || FourCc(chunk, 4, "IEND"))
            {
                break;
            }

            await reader.SkipAsync((long)BE32(chunk, 0) + 4, ct); // data + CRC
        }

        return ((int)width, (int)height);
    }

    // ---------- JPEG: walk the markers until the first SOFn ----------

    private static async Task<(int Width, int Height)> ReadJpegAsync(HeaderReader reader, CancellationToken ct)
    {
        await reader.SkipAsync(2, ct); // SOI

        var two = new byte[2];

        while (true)
        {
            if (await reader.ReadByteAsync(ct) != 0xFF)
            {
                throw new InvalidImageHeaderException("Expected a JPEG marker.");
            }

            int marker;
            do
            {
                marker = await reader.ReadByteAsync(ct);
            }
            while (marker == 0xFF);

            if (marker == 0x01 || (marker >= 0xD0 && marker <= 0xD7))
            {
                continue; // standalone markers without a length
            }

            if (marker == 0x00 || marker == 0xD8 || marker == 0xD9 || marker == 0xDA)
            {
                throw new InvalidImageHeaderException("No frame header before the image data.");
            }

            await reader.ReadExactAsync(two, ct);
            var segmentLength = BE16(two, 0);

            if (segmentLength < 2)
            {
                throw new InvalidImageHeaderException("Invalid JPEG segment length.");
            }

            if (IsStartOfFrame(marker))
            {
                if (segmentLength < 8)
                {
                    throw new InvalidImageHeaderException("JPEG frame header is too short.");
                }

                var sof = new byte[6]; // precision, height, width, components
                await reader.ReadExactAsync(sof, ct);

                var height = BE16(sof, 1);
                var width = BE16(sof, 3);

                if (width == 0 || height == 0)
                {
                    throw new InvalidImageHeaderException("JPEG dimensions are invalid.");
                }

                return (width, height);
            }

            await reader.SkipAsync(segmentLength - 2, ct);
        }
    }

    // SOF0..SOF15 except DHT (C4), JPG (C8) and DAC (CC).
    private static bool IsStartOfFrame(int marker) =>
        marker >= 0xC0 && marker <= 0xCF && marker != 0xC4 && marker != 0xC8 && marker != 0xCC;

    // ---------- WebP: first chunk is VP8 / VP8L / VP8X ----------

    private static async Task<(int Width, int Height)> ReadWebPAsync(HeaderReader reader, CancellationToken ct)
    {
        await reader.SkipAsync(12, ct); // RIFF + size + WEBP

        var chunk = new byte[8];
        await reader.ReadExactAsync(chunk, ct);
        var size = LE32(chunk, 4);

        int width;
        int height;

        if (FourCc(chunk, 0, "VP8 "))
        {
            if (size < 10)
            {
                throw new InvalidImageHeaderException("VP8 chunk is too short.");
            }

            var p = new byte[10];
            await reader.ReadExactAsync(p, ct);

            if (p[3] != 0x9D || p[4] != 0x01 || p[5] != 0x2A)
            {
                throw new InvalidImageHeaderException("VP8 start code is missing.");
            }

            width = LE16(p, 6) & 0x3FFF;
            height = LE16(p, 8) & 0x3FFF;
        }
        else if (FourCc(chunk, 0, "VP8L"))
        {
            if (size < 5)
            {
                throw new InvalidImageHeaderException("VP8L chunk is too short.");
            }

            var p = new byte[5];
            await reader.ReadExactAsync(p, ct);

            if (p[0] != 0x2F)
            {
                throw new InvalidImageHeaderException("VP8L signature is missing.");
            }

            var bits = LE32(p, 1);
            width = (int)(bits & 0x3FFF) + 1;
            height = (int)((bits >> 14) & 0x3FFF) + 1;
        }
        else if (FourCc(chunk, 0, "VP8X"))
        {
            if (size < 10)
            {
                throw new InvalidImageHeaderException("VP8X chunk is too short.");
            }

            var p = new byte[10];
            await reader.ReadExactAsync(p, ct);

            if ((p[0] & 0x02) != 0)
            {
                throw new InvalidImageHeaderException("Animated WebP is not supported.");
            }

            width = 1 + (p[4] | (p[5] << 8) | (p[6] << 16));
            height = 1 + (p[7] | (p[8] << 8) | (p[9] << 16));
        }
        else
        {
            throw new InvalidImageHeaderException("Unknown first WebP chunk.");
        }

        if (width <= 0 || height <= 0)
        {
            throw new InvalidImageHeaderException("WebP dimensions are invalid.");
        }

        return (width, height);
    }

    // ---------- byte helpers (no Span locals, they are used from async methods) ----------

    private static bool FourCc(byte[] b, int offset, string code) =>
        b[offset] == code[0] && b[offset + 1] == code[1] && b[offset + 2] == code[2] && b[offset + 3] == code[3];

    private static uint BE32(byte[] b, int offset) => BinaryPrimitives.ReadUInt32BigEndian(b.AsSpan(offset));

    private static int BE16(byte[] b, int offset) => BinaryPrimitives.ReadUInt16BigEndian(b.AsSpan(offset));

    private static uint LE32(byte[] b, int offset) => BinaryPrimitives.ReadUInt32LittleEndian(b.AsSpan(offset));

    private static int LE16(byte[] b, int offset) => BinaryPrimitives.ReadUInt16LittleEndian(b.AsSpan(offset));

    private sealed class InvalidImageHeaderException : Exception
    {
        public InvalidImageHeaderException(string message)
            : base(message)
        {
        }
    }

    /// <summary>Sequential reader over a possibly non-seekable stream with a hard byte budget.</summary>
    private sealed class HeaderReader
    {
        private readonly Stream _stream;
        private readonly long _limit;
        private readonly byte[] _one = new byte[1];
        private readonly byte[] _scratch = new byte[4096];

        private long _consumed;
        private byte[] _pending = Array.Empty<byte>();
        private int _pendingPos;
        private int _pendingLen;

        public HeaderReader(Stream stream, long limit)
        {
            _stream = stream;
            _limit = limit;
        }

        public async Task<int> ReadUpToAsync(byte[] buffer, CancellationToken ct)
        {
            var total = 0;

            while (total < buffer.Length)
            {
                var n = await _stream.ReadAsync(buffer.AsMemory(total), ct);
                if (n == 0)
                {
                    break;
                }

                total += n;
            }

            Consume(total);
            return total;
        }

        /// <summary>Re-serves bytes that were already read (and already counted against the budget).</summary>
        public void PushBack(byte[] buffer, int count)
        {
            _pending = buffer;
            _pendingPos = 0;
            _pendingLen = count;
        }

        public async ValueTask ReadExactAsync(Memory<byte> destination, CancellationToken ct)
        {
            var filled = 0;

            while (filled < destination.Length && _pendingPos < _pendingLen)
            {
                destination.Span[filled++] = _pending[_pendingPos++];
            }

            if (filled == destination.Length)
            {
                return;
            }

            Consume(destination.Length - filled);

            while (filled < destination.Length)
            {
                var n = await _stream.ReadAsync(destination[filled..], ct);
                if (n == 0)
                {
                    throw new InvalidImageHeaderException("Unexpected end of file.");
                }

                filled += n;
            }
        }

        public async ValueTask<int> ReadByteAsync(CancellationToken ct)
        {
            await ReadExactAsync(_one, ct);
            return _one[0];
        }

        public async ValueTask SkipAsync(long count, CancellationToken ct)
        {
            while (count > 0)
            {
                var n = (int)Math.Min(count, _scratch.Length);
                await ReadExactAsync(_scratch.AsMemory(0, n), ct);
                count -= n;
            }
        }

        private void Consume(long count)
        {
            if (_consumed + count > _limit)
            {
                throw new InvalidImageHeaderException("Image header is larger than the allowed budget.");
            }

            _consumed += count;
        }
    }
}
