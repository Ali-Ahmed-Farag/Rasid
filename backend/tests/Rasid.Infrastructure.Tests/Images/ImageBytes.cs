using System.Buffers.Binary;
using System.Text;
using Rasid.Application.DTOs.Images;

namespace Rasid.Infrastructure.Tests.Images;

internal sealed record ImageSample(byte[] Bytes, string ContentType, string FileName, ImageFormat Format);

/// <summary>Builds tiny header-only images from bytes. CRCs are zeros on purpose: the inspector never checks them.</summary>
internal static class ImageBytes
{
    public const int OneMegabyte = 1024 * 1024;

    public static ImageSample Make(string kind, int width = 64, int height = 48) => kind switch
    {
        "png" => new ImageSample(Png(width, height), "image/png", "photo.png", ImageFormat.Png),
        "png-text" => new ImageSample(Png(width, height, textChunkBytes: 20), "image/png", "photo.png", ImageFormat.Png),
        "jpeg" => new ImageSample(Jpeg(width, height), "image/jpeg", "photo.jpg", ImageFormat.Jpeg),
        "jpeg-progressive" => new ImageSample(Jpeg(width, height, progressive: true), "image/jpeg", "photo.jpeg", ImageFormat.Jpeg),
        "jpeg-dht" => new ImageSample(Jpeg(width, height, withDht: true), "image/jpeg", "photo.jpg", ImageFormat.Jpeg),
        "webp-lossy" => new ImageSample(WebPLossy(width, height), "image/webp", "photo.webp", ImageFormat.WebP),
        "webp-lossless" => new ImageSample(WebPLossless(width, height), "image/webp", "photo.webp", ImageFormat.WebP),
        "webp-extended" => new ImageSample(WebPExtended(width, height, animated: false), "image/webp", "photo.webp", ImageFormat.WebP),
        _ => throw new ArgumentOutOfRangeException(nameof(kind), kind, null),
    };

    public static ImageSample Corrupt(string name)
    {
        var png = Png(64, 48);
        var jpeg = Jpeg(64, 48);
        var webp = WebPLossy(64, 48);

        return name switch
        {
            "png-truncated" => new ImageSample(png[..16], "image/png", "a.png", ImageFormat.Png),
            "png-no-ihdr" => new ImageSample(Png(64, 48, skipIhdr: true), "image/png", "a.png", ImageFormat.Png),
            "png-zero-width" => new ImageSample(Png(0, 10), "image/png", "a.png", ImageFormat.Png),
            "png-header-too-big" => new ImageSample(Png(64, 48, textChunkBytes: 2 * OneMegabyte), "image/png", "a.png", ImageFormat.Png),
            "jpeg-truncated" => new ImageSample(jpeg[..6], "image/jpeg", "a.jpg", ImageFormat.Jpeg),
            "jpeg-no-sof" => new ImageSample(JpegWithoutSof(), "image/jpeg", "a.jpg", ImageFormat.Jpeg),
            "jpeg-zero-height" => new ImageSample(Jpeg(64, 0), "image/jpeg", "a.jpg", ImageFormat.Jpeg),
            "jpeg-garbage-marker" => new ImageSample(
                new byte[] { 0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x04, 0x00, 0x00, 0x12, 0x34 },
                "image/jpeg",
                "a.jpg",
                ImageFormat.Jpeg),
            "webp-truncated" => new ImageSample(webp[..20], "image/webp", "a.webp", ImageFormat.WebP),
            "webp-unknown-chunk" => new ImageSample(Riff(WebPChunk("JUNK", new byte[16])), "image/webp", "a.webp", ImageFormat.WebP),
            "webp-zero-width" => new ImageSample(WebPLossy(0, 10), "image/webp", "a.webp", ImageFormat.WebP),
            _ => throw new ArgumentOutOfRangeException(nameof(name), name, null),
        };
    }

    // ---------- PNG ----------

    public static byte[] Png(int width, int height, bool animated = false, int textChunkBytes = 0, bool skipIhdr = false)
    {
        using var ms = new MemoryStream();
        ms.Write(new byte[] { 0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A });

        if (skipIhdr)
        {
            PngChunk(ms, "tEXt", new byte[4]);
        }
        else
        {
            var ihdr = new byte[13];
            BinaryPrimitives.WriteUInt32BigEndian(ihdr.AsSpan(0), (uint)width);
            BinaryPrimitives.WriteUInt32BigEndian(ihdr.AsSpan(4), (uint)height);
            ihdr[8] = 8;
            ihdr[9] = 6;
            PngChunk(ms, "IHDR", ihdr);
        }

        if (textChunkBytes > 0)
        {
            PngChunk(ms, "tEXt", new byte[textChunkBytes]);
        }

        if (animated)
        {
            PngChunk(ms, "acTL", new byte[] { 0, 0, 0, 2, 0, 0, 0, 0 });
        }

        PngChunk(ms, "IDAT", new byte[] { 0x78, 0x9C, 0x03, 0x00, 0x00, 0x00, 0x00, 0x01 });
        PngChunk(ms, "IEND", Array.Empty<byte>());

        return ms.ToArray();
    }

    private static void PngChunk(Stream stream, string type, byte[] data)
    {
        var length = new byte[4];
        BinaryPrimitives.WriteUInt32BigEndian(length, (uint)data.Length);
        stream.Write(length);
        stream.Write(Encoding.ASCII.GetBytes(type));
        stream.Write(data);
        stream.Write(new byte[4]);
    }

    // ---------- JPEG ----------

    public static byte[] Jpeg(int width, int height, bool progressive = false, bool withDht = false)
    {
        using var ms = new MemoryStream();
        ms.Write(new byte[] { 0xFF, 0xD8 });

        JpegSegment(ms, 0xE0, new byte[] { 0x4A, 0x46, 0x49, 0x46, 0x00, 1, 1, 0, 0, 1, 0, 1, 0, 0 });

        if (withDht)
        {
            JpegSegment(ms, 0xC4, new byte[17]);
        }

        var sof = new byte[15];
        sof[0] = 8;
        BinaryPrimitives.WriteUInt16BigEndian(sof.AsSpan(1), (ushort)height);
        BinaryPrimitives.WriteUInt16BigEndian(sof.AsSpan(3), (ushort)width);
        sof[5] = 3;
        JpegSegment(ms, progressive ? (byte)0xC2 : (byte)0xC0, sof);

        JpegSegment(ms, 0xDA, new byte[] { 3, 1, 0, 2, 0x11, 3, 0x11, 0, 63, 0 });
        ms.Write(new byte[] { 0xFF, 0xD9 });

        return ms.ToArray();
    }

    public static byte[] JpegWithoutSof()
    {
        using var ms = new MemoryStream();
        ms.Write(new byte[] { 0xFF, 0xD8 });
        JpegSegment(ms, 0xE0, new byte[] { 0x4A, 0x46, 0x49, 0x46, 0x00, 1, 1, 0, 0, 1, 0, 1, 0, 0 });
        JpegSegment(ms, 0xDA, new byte[] { 3, 1, 0, 2, 0x11, 3, 0x11, 0, 63, 0 });
        ms.Write(new byte[] { 0xFF, 0xD9 });
        return ms.ToArray();
    }

    private static void JpegSegment(Stream stream, byte marker, byte[] payload)
    {
        var length = new byte[2];
        BinaryPrimitives.WriteUInt16BigEndian(length, (ushort)(payload.Length + 2));
        stream.Write(new byte[] { 0xFF, marker });
        stream.Write(length);
        stream.Write(payload);
    }

    // ---------- WebP ----------

    public static byte[] WebPLossy(int width, int height)
    {
        var data = new byte[10];
        data[0] = 0x30;
        data[1] = 0x01;
        data[3] = 0x9D;
        data[4] = 0x01;
        data[5] = 0x2A;
        BinaryPrimitives.WriteUInt16LittleEndian(data.AsSpan(6), (ushort)width);
        BinaryPrimitives.WriteUInt16LittleEndian(data.AsSpan(8), (ushort)height);
        return Riff(WebPChunk("VP8 ", data));
    }

    public static byte[] WebPLossless(int width, int height)
    {
        var data = new byte[5];
        data[0] = 0x2F;
        var bits = (uint)(width - 1) | ((uint)(height - 1) << 14);
        BinaryPrimitives.WriteUInt32LittleEndian(data.AsSpan(1), bits);
        return Riff(WebPChunk("VP8L", data));
    }

    public static byte[] WebPExtended(int width, int height, bool animated)
    {
        var data = new byte[10];
        data[0] = animated ? (byte)0x02 : (byte)0x00;
        WriteUInt24(data, 4, width - 1);
        WriteUInt24(data, 7, height - 1);

        return animated
            ? Riff(WebPChunk("VP8X", data), WebPChunk("ANIM", new byte[6]))
            : Riff(WebPChunk("VP8X", data), WebPChunk("VP8 ", new byte[10]));
    }

    private static void WriteUInt24(byte[] buffer, int offset, int value)
    {
        buffer[offset] = (byte)(value & 0xFF);
        buffer[offset + 1] = (byte)((value >> 8) & 0xFF);
        buffer[offset + 2] = (byte)((value >> 16) & 0xFF);
    }

    private static byte[] WebPChunk(string fourCc, byte[] data)
    {
        using var ms = new MemoryStream();
        var size = new byte[4];
        BinaryPrimitives.WriteUInt32LittleEndian(size, (uint)data.Length);
        ms.Write(Encoding.ASCII.GetBytes(fourCc));
        ms.Write(size);
        ms.Write(data);

        if (data.Length % 2 == 1)
        {
            ms.WriteByte(0);
        }

        return ms.ToArray();
    }

    private static byte[] Riff(params byte[][] chunks)
    {
        using var body = new MemoryStream();
        body.Write(Encoding.ASCII.GetBytes("WEBP"));

        foreach (var chunk in chunks)
        {
            body.Write(chunk);
        }

        var size = new byte[4];
        BinaryPrimitives.WriteUInt32LittleEndian(size, (uint)body.Length);

        using var ms = new MemoryStream();
        ms.Write(Encoding.ASCII.GetBytes("RIFF"));
        ms.Write(size);
        ms.Write(body.ToArray());
        return ms.ToArray();
    }
}
