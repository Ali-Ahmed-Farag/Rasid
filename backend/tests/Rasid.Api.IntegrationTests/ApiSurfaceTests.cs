using System.Net;
using System.Text.Json;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;

namespace Rasid.Api.IntegrationTests;

/// <summary>سطح الـ API: Swagger بالأمثلة والـ Bearer، و/health/ready.</summary>
[Collection(SqlServerCollection.Name)]
public class ApiSurfaceTests
{
    private const string UnreachableConnection =
        "Server=127.0.0.1,1;Database=unreachable;Trusted_Connection=True;TrustServerCertificate=True;Connect Timeout=2";

    private readonly SqlServerFixture _fixture;

    public ApiSurfaceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    [Fact]
    public async Task Swagger_documents_the_five_auth_endpoints_with_examples_and_bearer()
    {
        var client = (await _fixture.GetSharedApiAsync()).CreateClient();

        var response = await client.GetAsync("/swagger/v1/swagger.json");

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        using var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        var root = json.RootElement;
        var paths = root.GetProperty("paths");

        paths.GetProperty("/api/auth/register").TryGetProperty("post", out _).Should().BeTrue();
        paths.GetProperty("/api/auth/login").TryGetProperty("post", out _).Should().BeTrue();
        paths.GetProperty("/api/auth/refresh").TryGetProperty("post", out _).Should().BeTrue();
        paths.GetProperty("/api/auth/logout").TryGetProperty("post", out _).Should().BeTrue();
        paths.GetProperty("/api/auth/me").TryGetProperty("get", out _).Should().BeTrue();

        // أمثلة الطلبات والردود.
        var schemas = root.GetProperty("components").GetProperty("schemas");
        schemas.GetProperty("RegisterRequest").GetProperty("example").GetProperty("email").GetString()
            .Should().Be("user@example.com");
        schemas.GetProperty("AuthResponse").GetProperty("example").GetProperty("user").GetProperty("role").GetString()
            .Should().Be("User");
        schemas.GetProperty("ApiError").GetProperty("example").GetProperty("code").GetString()
            .Should().Be("validation_error");

        // الـ Bearer: معرّف، ومطلوب على me وlogout بس مش على login.
        root.GetProperty("components").GetProperty("securitySchemes").GetProperty("Bearer").GetProperty("scheme").GetString()
            .Should().Be("bearer");
        paths.GetProperty("/api/auth/me").GetProperty("get").GetProperty("security").GetArrayLength().Should().BeGreaterThan(0);
        paths.GetProperty("/api/auth/logout").GetProperty("post").GetProperty("security").GetArrayLength().Should().BeGreaterThan(0);
        paths.GetProperty("/api/auth/login").GetProperty("post").TryGetProperty("security", out _).Should().BeFalse();
    }

    [Fact]
    public async Task Ready_is_healthy_when_the_database_is_reachable_and_migrated()
    {
        var client = (await _fixture.GetSharedApiAsync()).CreateClient();

        var response = await client.GetAsync("/health/ready");

        response.StatusCode.Should().Be(HttpStatusCode.OK);
    }

    [Fact]
    public async Task Ready_is_503_when_the_database_is_unreachable_but_live_stays_200()
    {
        var settings = new Dictionary<string, string?> { ["Database:MigrateOnStartup"] = "false" };
        await using var factory = new AuthApiFactory(UnreachableConnection, "Development", settings);
        var client = factory.CreateClient();

        var ready = await client.GetAsync("/health/ready");
        var live = await client.GetAsync("/health/live");

        ready.StatusCode.Should().Be(HttpStatusCode.ServiceUnavailable);
        (await ready.Content.ReadAsStringAsync()).Should().Be("Unhealthy");
        live.StatusCode.Should().Be(HttpStatusCode.OK);
    }
}
