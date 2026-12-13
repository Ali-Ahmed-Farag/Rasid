using System.Buffers.Binary;
using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Images;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Application.Services;
using Rasid.Application.Validators;
using Rasid.Domain.Enums;
using Rasid.Infrastructure.Images;
using Rasid.Infrastructure.Persistence;
using static Rasid.Api.IntegrationTests.TestSupport.ClaimerHarness;
using static Rasid.Api.IntegrationTests.TestSupport.CompletionHarness;
using MsOptions = Microsoft.Extensions.Options.Options;

namespace Rasid.Api.IntegrationTests;

public sealed class ImageScanServiceTests : IClassFixture<SqlServerFixture>, IDisposable
{
    private readonly SqlServerFixture _fixture;
    private readonly string _directory = Path.Combine(Path.GetTempPath(), "rasid-tests-" + Guid.NewGuid().ToString("N"));
    private readonly TempFileStore _files;
    private readonly ClaimerClock _clock = new(Start);

    public ImageScanServiceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
        _files = TestFiles.CreateStore(_directory);
    }

    public void Dispose()
    {
        if (Directory.Exists(_directory))
        {
            Directory.Delete(_directory, true);
        }
    }

    private int FileCount() => Directory.GetFiles(_directory).Length;

    private ScanService CreateService(AppDbContext db, Guid userId) =>
        new(
            db,
            new StubCurrentUser(userId),
            _clock,
            new ScanCanceller(db, _clock, _files),
            MsOptions.Create(new ScanOptions()),
            new CreateScanRequestValidator(),
            new PageQueryValidator(),
            new ImageInspector(MsOptions.Create(new ImageOptions())),
            _files);

    // header بس: signature + IHDR + IDAT فاضي (الفحص ما بيعملش decode).
    private static byte[] Png(int width = 10, int height = 10)
    {
        var bytes = new byte[41];
        new byte[] { 0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A }.CopyTo(bytes, 0);
        BinaryPrimitives.WriteInt32BigEndian(bytes.AsSpan(8), 13);
        "IHDR"u8.CopyTo(bytes.AsSpan(12));
        BinaryPrimitives.WriteInt32BigEndian(bytes.AsSpan(16), width);
        BinaryPrimitives.WriteInt32BigEndian(bytes.AsSpan(20), height);
        bytes[24] = 8;
        bytes[25] = 2;
        "IDAT"u8.CopyTo(bytes.AsSpan(37));
        return bytes;
    }

    private static ImageUpload Upload(byte[] bytes, long? length = null) =>
        new(new MemoryStream(bytes), length ?? bytes.Length, "image/png", "photo.png");

    private async Task<(string Cs, Guid UserId, Guid ScanId)> CreatedScanAsync()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);

        await using var context = SqlServerFixture.CreateContext(cs);
        var accepted = await CreateService(context, userId).CreateImageAsync(Upload(Png()));

        return (cs, userId, accepted.Id);
    }

    private async Task AssertCleanedAsync(string cs, Guid scanId, ScanStatus status)
    {
        var scan = await LoadScanAsync(cs, scanId);

        scan.Status.Should().Be(status);
        scan.TempFileRef.Should().BeNull();
        scan.Job!.TempFileRef.Should().BeNull();
        FileCount().Should().Be(0);
    }

    [Fact]
    public async Task Create_saves_the_whole_file_and_writes_scan_and_job_with_85s_deadline()
    {
        var (cs, _, scanId) = await CreatedScanAsync();

        var scan = await LoadScanAsync(cs, scanId);

        scan.InputType.Should().Be(InputType.Image);
        scan.Status.Should().Be(ScanStatus.Pending);
        scan.Content.Should().BeNull();
        scan.DeadlineAt.Should().Be(Start.AddSeconds(85));
        scan.TempFileRef.Should().NotBeNull();
        scan.Job!.TempFileRef.Should().Be(scan.TempFileRef);

        await using var stored = _files.OpenRead(scan.TempFileRef!);
        stored.Length.Should().Be(Png().Length);
    }

    public static TheoryData<byte[], long?, string> Rejected => new()
    {
        { new byte[64], null, ErrorCodes.UnsupportedMediaType },
        { Png(), 11L * 1024 * 1024, ErrorCodes.FileTooLarge },
        { Png(width: 5000), null, ErrorCodes.ImageUnsupported },
    };

    [Theory]
    [MemberData(nameof(Rejected))]
    public async Task Rejected_upload_leaves_no_row_and_no_file(byte[] bytes, long? length, string code)
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();
        var userId = await SeedUserAsync(cs);

        await using var context = SqlServerFixture.CreateContext(cs);
        var act = () => CreateService(context, userId).CreateImageAsync(Upload(bytes, length));

        (await act.Should().ThrowAsync<AppException>()).Which.Code.Should().Be(code);
        (await context.Scans.CountAsync()).Should().Be(0);
        (await context.ScanJobs.CountAsync()).Should().Be(0);
        FileCount().Should().Be(0);
    }

    [Fact]
    public async Task Failed_transaction_after_saving_deletes_the_file()
    {
        var cs = await _fixture.CreateMigratedDatabaseAsync();

        await using var context = SqlServerFixture.CreateContext(cs);

        // مستخدم مش موجود = الـ FK بيفشل بعد ما الملف اتحفظ.
        var act = () => CreateService(context, Guid.NewGuid()).CreateImageAsync(Upload(Png()));

        await act.Should().ThrowAsync<DbUpdateException>();
        FileCount().Should().Be(0);
    }

    [Fact]
    public async Task Cancel_deletes_the_file()
    {
        var (cs, userId, scanId) = await CreatedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        await CreateService(context, userId).CancelAsync(scanId);

        await AssertCleanedAsync(cs, scanId, ScanStatus.Cancelled);
    }

    [Fact]
    public async Task Delete_deletes_the_file()
    {
        var (cs, userId, scanId) = await CreatedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        await CreateService(context, userId).DeleteAsync(scanId);

        (await context.Scans.AsNoTracking().CountAsync()).Should().Be(0);
        FileCount().Should().Be(0);
    }

    [Fact]
    public async Task Complete_deletes_the_file()
    {
        var (cs, _, scanId) = await CreatedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        await Create(context, _clock, files: _files).ClaimNextAsync("worker-1");

        (await CreateCompletion(context, _clock, _files).CompleteAsync(scanId, "worker-1", SampleResult())).Should().BeTrue();

        await AssertCleanedAsync(cs, scanId, ScanStatus.Completed);
    }

    [Fact]
    public async Task Rolled_back_completion_keeps_the_file()
    {
        var (cs, _, scanId) = await CreatedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        await Create(context, _clock, files: _files).ClaimNextAsync("worker-1");

        var act = () => CreateCompletion(context, _clock, _files).CompleteAsync(scanId, "worker-1", SampleResult(sourcesCount: 9));

        await act.Should().ThrowAsync<ArgumentOutOfRangeException>();
        FileCount().Should().Be(1);
    }

    [Fact]
    public async Task Fail_deletes_the_file()
    {
        var (cs, _, scanId) = await CreatedScanAsync();

        await using var context = SqlServerFixture.CreateContext(cs);
        await Create(context, _clock, files: _files).ClaimNextAsync("worker-1");

        (await CreateCompletion(context, _clock, _files).FailAsync(scanId, "worker-1", ErrorCodes.AiTimeout)).Should().BeTrue();

        await AssertCleanedAsync(cs, scanId, ScanStatus.Failed);
    }

    [Fact]
    public async Task Sweeper_deletes_the_file_of_an_expired_scan()
    {
        var (cs, _, scanId) = await CreatedScanAsync();
        _clock.UtcNow = Start.AddSeconds(86);

        await using var context = SqlServerFixture.CreateContext(cs);
        (await Create(context, _clock, files: _files).FailExpiredAsync()).Should().Be(1);

        await AssertCleanedAsync(cs, scanId, ScanStatus.Failed);
    }

    [Fact]
    public async Task Claim_after_the_deadline_deletes_the_file()
    {
        var (cs, _, scanId) = await CreatedScanAsync();
        _clock.UtcNow = Start.AddSeconds(86);

        await using var context = SqlServerFixture.CreateContext(cs);
        (await Create(context, _clock, files: _files).ClaimNextAsync("worker-1")).Should().BeNull();

        await AssertCleanedAsync(cs, scanId, ScanStatus.Failed);
    }

    private sealed class StubCurrentUser(Guid userId) : ICurrentUser
    {
        public Guid? UserId => userId;

        public Guid? SessionId => Guid.NewGuid();

        public UserRole? Role => UserRole.User;

        public bool IsAuthenticated => true;

        public bool IsReviewer => false;

        public bool IsAdmin => false;
    }
}
