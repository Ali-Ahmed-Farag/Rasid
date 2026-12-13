using Rasid.Application.Options;
using Rasid.Infrastructure.Images;

namespace Rasid.Infrastructure.Tests.Images;

public sealed class TempFileStoreTests : IDisposable
{
    private readonly string _root = Path.Combine(Path.GetTempPath(), "rasid-tests-" + Guid.NewGuid().ToString("N"));
    private readonly string _dir;

    public TempFileStoreTests()
    {
        _dir = Path.Combine(_root, "tmp");
    }

    public void Dispose()
    {
        if (Directory.Exists(_root))
        {
            Directory.Delete(_root, recursive: true);
        }
    }

    private TempFileStore CreateSut() =>
        new(Microsoft.Extensions.Options.Options.Create(new ImageOptions { TempDir = _dir }));

    private static MemoryStream Bytes(params byte[] data) => new(data);

    private string[] FilesInDir() => Directory.Exists(_dir) ? Directory.GetFiles(_dir) : Array.Empty<string>();

    private string Sentinel()
    {
        Directory.CreateDirectory(_root);
        var path = Path.Combine(_root, "sentinel.tmp");
        File.WriteAllText(path, "keep me");
        return path;
    }

    [Fact]
    public void The_directory_is_created_when_missing()
    {
        Directory.Exists(_dir).Should().BeFalse();

        _ = CreateSut();

        Directory.Exists(_dir).Should().BeTrue();
    }

    [Fact]
    public async Task Save_returns_a_guid_reference_and_names_the_file_after_it()
    {
        var sut = CreateSut();

        var fileRef = await sut.SaveAsync(Bytes(1, 2, 3), CancellationToken.None);

        fileRef.Should().MatchRegex("^[0-9a-f]{32}$");
        Guid.TryParseExact(fileRef, "N", out _).Should().BeTrue();
        FilesInDir().Should().ContainSingle().Which.Should().Be(Path.Combine(_dir, fileRef + ".tmp"));
    }

    [Fact]
    public async Task Each_save_gets_a_different_reference()
    {
        var sut = CreateSut();

        var first = await sut.SaveAsync(Bytes(1), CancellationToken.None);
        var second = await sut.SaveAsync(Bytes(1), CancellationToken.None);

        first.Should().NotBe(second);
        FilesInDir().Should().HaveCount(2);
    }

    [Fact]
    public async Task Saved_content_is_read_back_unchanged()
    {
        var sut = CreateSut();
        var data = new byte[2 * ImageBytes.OneMegabyte + 17];
        new Random(42).NextBytes(data);

        var fileRef = await sut.SaveAsync(new CountingStream(new MemoryStream(data)), CancellationToken.None);

        await using var read = sut.OpenRead(fileRef);
        using var copy = new MemoryStream();
        await read.CopyToAsync(copy);

        copy.ToArray().Should().Equal(data);
    }

    [Fact]
    public async Task Delete_removes_the_file()
    {
        var sut = CreateSut();
        var fileRef = await sut.SaveAsync(Bytes(1), CancellationToken.None);

        await sut.DeleteAsync(fileRef, CancellationToken.None);

        FilesInDir().Should().BeEmpty();
    }

    [Fact]
    public async Task Delete_of_a_missing_file_does_not_throw()
    {
        var sut = CreateSut();

        var act = () => sut.DeleteAsync(Guid.NewGuid().ToString("N"), CancellationToken.None);

        await act.Should().NotThrowAsync();
    }

    [Fact]
    public async Task Delete_is_idempotent()
    {
        var sut = CreateSut();
        var fileRef = await sut.SaveAsync(Bytes(1), CancellationToken.None);

        await sut.DeleteAsync(fileRef, CancellationToken.None);
        var act = () => sut.DeleteAsync(fileRef, CancellationToken.None);

        await act.Should().NotThrowAsync();
    }

    [Fact]
    public void OpenRead_of_a_missing_file_throws_FileNotFound()
    {
        var sut = CreateSut();

        var act = () => sut.OpenRead(Guid.NewGuid().ToString("N"));

        act.Should().Throw<FileNotFoundException>();
    }

    // ---------- path traversal / malformed references ----------

    [Theory]
    [InlineData("../sentinel")]
    [InlineData("..\\sentinel")]
    [InlineData("..%2Fsentinel")]
    [InlineData("sentinel")]
    [InlineData("")]
    [InlineData("   ")]
    [InlineData("not-a-guid")]
    [InlineData("6f9619ff-8b86-d011-b42d-00c04fc964ff")]
    [InlineData("6F9619FF8B86D011B42D00C04FC964FF")]
    [InlineData("6f9619ff8b86d011b42d00c04fc964ff.tmp")]
    [InlineData(null)]
    public async Task Malformed_references_are_rejected_and_never_touch_files_outside_the_directory(string? fileRef)
    {
        var sut = CreateSut();
        var sentinel = Sentinel();

        var open = () => sut.OpenRead(fileRef!);
        var delete = () => sut.DeleteAsync(fileRef!, CancellationToken.None);

        open.Should().Throw<ArgumentException>();
        await delete.Should().NotThrowAsync();
        File.Exists(sentinel).Should().BeTrue();
    }

    [Fact]
    public async Task An_absolute_path_reference_is_rejected_and_the_target_survives()
    {
        var sut = CreateSut();
        var sentinel = Sentinel();

        var open = () => sut.OpenRead(sentinel);
        var delete = () => sut.DeleteAsync(sentinel, CancellationToken.None);

        open.Should().Throw<ArgumentException>();
        await delete.Should().NotThrowAsync();
        File.Exists(sentinel).Should().BeTrue();
    }

    // ---------- failed / cancelled saves leave nothing behind ----------

    [Fact]
    public async Task A_stream_that_fails_midway_leaves_no_file_behind()
    {
        var sut = CreateSut();

        var act = () => sut.SaveAsync(new FailingStream(), CancellationToken.None);

        await act.Should().ThrowAsync<IOException>();
        FilesInDir().Should().BeEmpty();
    }

    [Fact]
    public async Task A_cancelled_save_leaves_no_file_behind()
    {
        var sut = CreateSut();
        using var cts = new CancellationTokenSource();
        await cts.CancelAsync();

        var act = () => sut.SaveAsync(Bytes(1, 2, 3), cts.Token);

        await act.Should().ThrowAsync<OperationCanceledException>();
        FilesInDir().Should().BeEmpty();
    }

    // ---------- orphans ----------

    [Fact]
    public async Task ListOrphans_returns_only_old_temp_files_named_by_guid()
    {
        var sut = CreateSut();
        var oldRef = await sut.SaveAsync(Bytes(1), CancellationToken.None);
        var freshRef = await sut.SaveAsync(Bytes(2), CancellationToken.None);

        var old = DateTime.UtcNow.AddMinutes(-30);
        File.SetLastWriteTimeUtc(Path.Combine(_dir, oldRef + ".tmp"), old);

        foreach (var stranger in new[] { "notes.txt", "not-a-guid.tmp", Guid.NewGuid().ToString("N") + ".tmpx" })
        {
            var path = Path.Combine(_dir, stranger);
            File.WriteAllText(path, "x");
            File.SetLastWriteTimeUtc(path, old);
        }

        var orphans = await sut.ListOrphansAsync(DateTime.UtcNow.AddMinutes(-15), CancellationToken.None);

        orphans.Should().Equal(oldRef);
        orphans.Should().NotContain(freshRef);
    }

    [Fact]
    public async Task ListOrphans_is_empty_when_the_directory_was_removed()
    {
        var sut = CreateSut();
        Directory.Delete(_dir, recursive: true);

        var orphans = await sut.ListOrphansAsync(DateTime.UtcNow, CancellationToken.None);

        orphans.Should().BeEmpty();
    }

    [Fact]
    public async Task Save_recreates_the_directory_if_it_was_removed()
    {
        var sut = CreateSut();
        Directory.Delete(_dir, recursive: true);

        var fileRef = await sut.SaveAsync(Bytes(1), CancellationToken.None);

        File.Exists(Path.Combine(_dir, fileRef + ".tmp")).Should().BeTrue();
    }

    private sealed class FailingStream : Stream
    {
        private int _calls;

        public override bool CanRead => true;

        public override bool CanSeek => false;

        public override bool CanWrite => false;

        public override long Length => throw new NotSupportedException();

        public override long Position
        {
            get => throw new NotSupportedException();
            set => throw new NotSupportedException();
        }

        public override void Flush()
        {
        }

        public override int Read(byte[] buffer, int offset, int count) => throw new IOException("boom");

        public override ValueTask<int> ReadAsync(Memory<byte> buffer, CancellationToken cancellationToken = default)
        {
            if (_calls++ == 0)
            {
                buffer.Span[0] = 1;
                return ValueTask.FromResult(1);
            }

            throw new IOException("boom");
        }

        public override long Seek(long offset, SeekOrigin origin) => throw new NotSupportedException();

        public override void SetLength(long value) => throw new NotSupportedException();

        public override void Write(byte[] buffer, int offset, int count) => throw new NotSupportedException();
    }
}
