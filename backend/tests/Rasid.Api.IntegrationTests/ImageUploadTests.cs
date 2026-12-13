using System.Buffers.Binary;
using System.Collections.Concurrent;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public sealed class ImageUploadTests
{
    private const string Url = "/api/scans/image";
    private const string Password = "Passw0rdX";
    private const string Png = "image/png";

    private static readonly JsonSerializerOptions JsonOptions = new(JsonSerializerDefaults.Web);

    private readonly SqlServerFixture _fixture;

    public ImageUploadTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    [Fact]
    public async Task Valid_image_returns_202_with_the_accepted_shape_and_no_store()
    {
        var client = await UserClientAsync();

        var response = await client.PostAsync(Url, Form(PngBytes()));

        response.StatusCode.Should().Be(HttpStatusCode.Accepted);
        response.Headers.CacheControl!.NoStore.Should().BeTrue();
        using var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        json.RootElement.EnumerateObject().Select(p => p.Name)
            .Should().BeEquivalentTo("id", "status", "inputType", "createdAt");
        json.RootElement.GetProperty("status").GetString().Should().Be("Pending");
        json.RootElement.GetProperty("inputType").GetString().Should().Be("Image");
        (await ScanCountAsync(client)).Should().Be(1);
    }

    [Theory]
    [InlineData(11 * 1024 * 1024)] // الجسم كله فوق 11 MiB
    [InlineData((10 * 1024 * 1024) + 1)] // الجسم مقبول والملف فوق 10 MiB
    public async Task Too_large_upload_returns_413_without_a_scan(int size)
    {
        var client = await UserClientAsync();
        var bytes = new byte[size];
        PngBytes().CopyTo(bytes, 0);

        var response = await client.PostAsync(Url, Form(bytes));

        await AssertRejectedAsync(client, response, HttpStatusCode.RequestEntityTooLarge, ErrorCodes.FileTooLarge);
    }

    [Theory]
    [InlineData("image/jpeg", "photo.png")]
    [InlineData("image/png", "photo.jpg")]
    [InlineData("application/pdf", "photo.pdf")]
    public async Task Type_mismatch_returns_415_without_a_scan(string contentType, string fileName)
    {
        var client = await UserClientAsync();

        var response = await client.PostAsync(Url, Form(PngBytes(), contentType, fileName));

        await AssertRejectedAsync(client, response, HttpStatusCode.UnsupportedMediaType, ErrorCodes.UnsupportedMediaType);
    }

    [Fact]
    public async Task Non_multipart_body_returns_415()
    {
        var client = await UserClientAsync();

        var response = await client.PostAsync(Url, new StringContent("{}", Encoding.UTF8, "application/json"));

        await AssertRejectedAsync(client, response, HttpStatusCode.UnsupportedMediaType, ErrorCodes.UnsupportedMediaType);
    }

    public static TheoryData<string> UnsupportedImages() => new() { "too-wide", "animated", "corrupt" };

    [Theory]
    [MemberData(nameof(UnsupportedImages))]
    public async Task Unsupported_image_returns_422_without_a_scan(string kind)
    {
        var client = await UserClientAsync();
        var bytes = kind switch
        {
            "too-wide" => PngBytes(width: 4097),
            "animated" => PngBytes(extraChunk: "acTL"),
            _ => PngBytes()[..20],
        };

        var response = await client.PostAsync(Url, Form(bytes));

        await AssertRejectedAsync(client, response, HttpStatusCode.UnprocessableEntity, ErrorCodes.ImageUnsupported);
    }

    public static TheoryData<string> InvalidForms() => new() { "no-file", "two-files", "extra-field" };

    [Theory]
    [MemberData(nameof(InvalidForms))]
    public async Task Wrong_form_shape_returns_400_on_the_file_field(string kind)
    {
        var client = await UserClientAsync();
        var form = kind == "no-file" ? Form(PngBytes(), field: "photo") : Form(PngBytes());

        if (kind == "two-files")
        {
            form.Add(FilePart(PngBytes(), Png), "file", "second.png");
        }

        if (kind == "extra-field")
        {
            form.Add(new StringContent("x"), "note");
        }

        var response = await client.PostAsync(Url, form);

        var error = await AssertRejectedAsync(client, response, HttpStatusCode.BadRequest, ErrorCodes.ValidationError);
        error.Details!.Single().Field.Should().Be("file");
    }

    [Fact]
    public async Task Upload_without_a_token_returns_401()
    {
        var client = (await _fixture.GetSharedApiAsync()).CreateClient();

        var response = await client.PostAsync(Url, Form(PngBytes()));

        response.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    [Theory]
    [InlineData(UserRole.Reviewer)]
    [InlineData(UserRole.Admin)]
    public async Task Upload_is_forbidden_for_non_user_roles(UserRole role)
    {
        var client = await RoleClientAsync(role);

        var response = await client.PostAsync(Url, Form(PngBytes()));

        response.StatusCode.Should().Be(HttpStatusCode.Forbidden);
    }

    [Fact]
    public async Task Rejection_message_follows_Accept_Language()
    {
        var client = await UserClientAsync();

        client.DefaultRequestHeaders.AcceptLanguage.ParseAdd("ar");
        var arabic = await ReadErrorAsync(await client.PostAsync(Url, Form(PngBytes(), "image/jpeg")));
        client.DefaultRequestHeaders.AcceptLanguage.Clear();
        client.DefaultRequestHeaders.AcceptLanguage.ParseAdd("en");
        var english = await ReadErrorAsync(await client.PostAsync(Url, Form(PngBytes(), "image/jpeg")));

        arabic.Code.Should().Be(english.Code);
        arabic.Message.Should().NotBe(english.Message);
    }

    [Fact]
    public async Task Logs_never_contain_the_file_name_or_content()
    {
        const string nameMarker = "secretfilenamemarker";
        const string contentMarker = "secretcontentmarker";
        var logs = new CapturingLoggerProvider();

        // بنستبدل الـ factory عشان نلتقط كل اللي بيتسجل قبل أي فلترة.
        await using var factory = (await _fixture.GetSharedApiAsync()).WithWebHostBuilder(builder =>
            builder.ConfigureTestServices(services => services.AddSingleton<ILoggerFactory>(
                _ => LoggerFactory.Create(logging => logging.SetMinimumLevel(LogLevel.Debug).AddProvider(logs)))));
        var client = factory.CreateClient();
        await RegisterAsync(client);
        var bytes = PngBytes(extraChunk: "tEXt", extraData: Encoding.ASCII.GetBytes(contentMarker));

        var accepted = await client.PostAsync(Url, Form(bytes, fileName: nameMarker + ".png"));
        var rejected = await client.PostAsync(Url, Form(bytes, "image/jpeg", nameMarker + ".png"));

        accepted.StatusCode.Should().Be(HttpStatusCode.Accepted);
        rejected.StatusCode.Should().Be(HttpStatusCode.UnsupportedMediaType);
        logs.Messages.Should().NotBeEmpty();
        logs.Messages.Should().NotContain(m => m.Contains(nameMarker) || m.Contains(contentMarker));
    }

    [Fact]
    public async Task Other_endpoints_reject_bodies_above_64_KiB()
    {
        var client = await UserClientAsync();
        var body = "{\"inputType\":\"Text\",\"content\":\"" + new string('a', 70 * 1024) + "\"}";

        var response = await client.PostAsync("/api/scans", new StringContent(body, Encoding.UTF8, "application/json"));

        await AssertRejectedAsync(client, response, HttpStatusCode.RequestEntityTooLarge, ErrorCodes.FileTooLarge);
    }

    [Fact]
    public async Task Swagger_documents_the_multipart_file_field()
    {
        var client = (await _fixture.GetSharedApiAsync()).CreateClient();

        using var json = JsonDocument.Parse(await client.GetStringAsync("/swagger/v1/swagger.json"));

        json.RootElement.GetProperty("paths").GetProperty(Url).GetProperty("post")
            .GetProperty("requestBody").GetProperty("content").GetProperty("multipart/form-data")
            .GetProperty("schema").GetProperty("properties").GetProperty("file").GetProperty("format").GetString()
            .Should().Be("binary");
    }

    private static async Task RegisterAsync(HttpClient client)
    {
        var response = await client.PostAsJsonAsync(
            "/api/auth/register",
            new RegisterRequest($"{Guid.NewGuid():N}@example.com", Password, "Ali"));
        response.StatusCode.Should().Be(HttpStatusCode.Created);

        var auth = (await response.Content.ReadFromJsonAsync<AuthResponse>(JsonOptions))!;
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", auth.AccessToken);
    }

    private async Task<HttpClient> UserClientAsync()
    {
        var client = (await _fixture.GetSharedApiAsync()).CreateClient();
        await RegisterAsync(client);

        return client;
    }

    private async Task<HttpClient> RoleClientAsync(UserRole role)
    {
        var factory = await _fixture.GetSharedApiAsync();
        var email = $"{Guid.NewGuid():N}@example.com";

        using (var scope = factory.Services.CreateScope())
        {
            var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
            var passwords = scope.ServiceProvider.GetRequiredService<IPasswordService>();
            db.Users.Add(User.CreateWithRole(email, "Test", passwords.Hash(Password), role, DateTime.UtcNow));
            await db.SaveChangesAsync();
        }

        var client = factory.CreateClient();
        var login = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, Password));
        var auth = (await login.Content.ReadFromJsonAsync<AuthResponse>(JsonOptions))!;
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", auth.AccessToken);

        return client;
    }

    private static async Task<int> ScanCountAsync(HttpClient client)
    {
        using var json = JsonDocument.Parse(await client.GetStringAsync("/api/scans"));

        return json.RootElement.GetProperty("total").GetInt32();
    }

    private static async Task<ApiError> ReadErrorAsync(HttpResponseMessage response) =>
        (await response.Content.ReadFromJsonAsync<ApiError>(JsonOptions))!;

    private static async Task<ApiError> AssertRejectedAsync(
        HttpClient client,
        HttpResponseMessage response,
        HttpStatusCode status,
        string code)
    {
        response.StatusCode.Should().Be(status);
        var error = await ReadErrorAsync(response);
        error.Code.Should().Be(code);
        (await ScanCountAsync(client)).Should().Be(0);

        return error;
    }

    private static ByteArrayContent FilePart(byte[] bytes, string contentType)
    {
        var part = new ByteArrayContent(bytes);
        part.Headers.ContentType = new MediaTypeHeaderValue(contentType);

        return part;
    }

    private static MultipartFormDataContent Form(
        byte[] bytes,
        string contentType = Png,
        string fileName = "photo.png",
        string field = "file") => new() { { FilePart(bytes, contentType), field, fileName } };

    /// <summary>Header-only PNG: signature, IHDR, one optional chunk, IDAT. CRCs are not verified.</summary>
    private static byte[] PngBytes(int width = 10, int height = 10, string? extraChunk = null, byte[]? extraData = null)
    {
        var ihdr = new byte[13];
        BinaryPrimitives.WriteInt32BigEndian(ihdr, width);
        BinaryPrimitives.WriteInt32BigEndian(ihdr.AsSpan(4), height);
        ihdr[8] = 8;
        ihdr[9] = 2;

        using var png = new MemoryStream();
        png.Write([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A]);
        WriteChunk(png, "IHDR", ihdr);

        if (extraChunk is not null)
        {
            WriteChunk(png, extraChunk, extraData ?? new byte[8]);
        }

        WriteChunk(png, "IDAT", []);

        return png.ToArray();
    }

    private static void WriteChunk(Stream stream, string type, byte[] data)
    {
        var length = new byte[4];
        BinaryPrimitives.WriteInt32BigEndian(length, data.Length);
        stream.Write(length);
        stream.Write(Encoding.ASCII.GetBytes(type));
        stream.Write(data);
        stream.Write(new byte[4]);
    }

    private sealed class CapturingLoggerProvider : ILoggerProvider
    {
        private readonly ConcurrentQueue<string> _messages = new();

        public IReadOnlyCollection<string> Messages => _messages.ToArray();

        public ILogger CreateLogger(string categoryName) => new CapturingLogger(_messages);

        public void Dispose()
        {
        }

        private sealed class CapturingLogger(ConcurrentQueue<string> messages) : ILogger
        {
            public IDisposable? BeginScope<TState>(TState state)
                where TState : notnull => null;

            public bool IsEnabled(LogLevel logLevel) => true;

            public void Log<TState>(
                LogLevel logLevel,
                EventId eventId,
                TState state,
                Exception? exception,
                Func<TState, Exception?, string> formatter) =>
                messages.Enqueue($"{formatter(state, exception)} {exception}");
        }
    }
}
