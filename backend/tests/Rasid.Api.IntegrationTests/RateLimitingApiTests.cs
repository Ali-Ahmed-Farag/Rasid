using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.DTOs.Auth;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public sealed class RateLimitingApiTests
{
    private const string Password = "Passw0rdX";

    private readonly SqlServerFixture _fixture;

    public RateLimitingApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<AuthApiFactory> FactoryAsync(params (string Key, string Value)[] overrides)
    {
        var settings = new Dictionary<string, string?> { ["RateLimiting:Enabled"] = "true" };
        foreach (var (key, value) in overrides)
        {
            settings[key] = value;
        }

        return new AuthApiFactory(await _fixture.CreateMigratedDatabaseAsync(), settings: settings);
    }

    private static async Task<string> RegisterAsync(HttpClient client)
    {
        var response = await client.PostAsJsonAsync(
            "/api/auth/register",
            new RegisterRequest($"{Guid.NewGuid():N}@example.com", Password, "Ali"));
        var body = await response.Content.ReadFromJsonAsync<JsonElement>();

        return body.GetProperty("accessToken").GetString()!;
    }

    private static Task<HttpResponseMessage> PostEmptyAsync(HttpClient client, string url) =>
        client.PostAsync(url, new StringContent("{}", Encoding.UTF8, "application/json"));

    private static async Task ShouldBeLimitedAfterAsync(int permits, Func<Task<HttpResponseMessage>> send)
    {
        for (var i = 0; i < permits; i++)
        {
            (await send()).StatusCode.Should().NotBe(HttpStatusCode.TooManyRequests);
        }

        var rejected = await send();

        rejected.StatusCode.Should().Be(HttpStatusCode.TooManyRequests);
        rejected.Headers.RetryAfter!.Delta.Should().BeGreaterThan(TimeSpan.Zero);
        var body = await rejected.Content.ReadFromJsonAsync<JsonElement>();
        body.GetProperty("code").GetString().Should().Be("rate_limited");
    }

    [Theory]
    [InlineData("/api/auth/login", 10)]
    [InlineData("/api/auth/register", 10)]
    [InlineData("/api/auth/refresh", 30)]
    public async Task Auth_routes_are_limited_per_ip(string url, int permits)
    {
        await using var factory = await FactoryAsync();
        var client = factory.CreateClient();

        await ShouldBeLimitedAfterAsync(permits, () => PostEmptyAsync(client, url));
    }

    [Fact]
    public async Task Login_and_register_have_separate_counters()
    {
        await using var factory = await FactoryAsync(("RateLimiting:AuthPerMinutePerIp", "1"));
        var client = factory.CreateClient();

        await PostEmptyAsync(client, "/api/auth/login");
        var register = await PostEmptyAsync(client, "/api/auth/register");

        register.StatusCode.Should().NotBe(HttpStatusCode.TooManyRequests);
    }

    [Fact]
    public async Task Public_alerts_are_limited_per_ip()
    {
        await using var factory = await FactoryAsync();
        var client = factory.CreateClient();

        await ShouldBeLimitedAfterAsync(60, () => client.GetAsync("/api/alerts"));
    }

    [Theory]
    [InlineData("/api/scans", "RateLimiting:ScansPerMinute", 10)]
    [InlineData("/api/scans", "RateLimiting:ScansPerDay", 3)]
    [InlineData("/api/scans/image", "RateLimiting:ImagesPerMinute", 5)]
    [InlineData("/api/reports", "RateLimiting:ReportsPerHour", 10)]
    public async Task User_routes_are_limited_per_user(string url, string setting, int permits)
    {
        await using var factory = await FactoryAsync((setting, permits.ToString()));
        var client = factory.CreateClient();
        var first = await RegisterAsync(client);
        var second = await RegisterAsync(client);

        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", first);
        await ShouldBeLimitedAfterAsync(permits, () => PostEmptyAsync(client, url));

        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", second);
        (await PostEmptyAsync(client, url)).StatusCode.Should().NotBe(HttpStatusCode.TooManyRequests);
    }

    [Fact]
    public async Task Image_scans_count_in_the_scan_limit_but_cancel_does_not()
    {
        await using var factory = await FactoryAsync(("RateLimiting:ScansPerMinute", "1"));
        var client = factory.CreateClient();
        client.DefaultRequestHeaders.Authorization =
            new AuthenticationHeaderValue("Bearer", await RegisterAsync(client));

        await PostEmptyAsync(client, "/api/scans/image");

        (await PostEmptyAsync(client, "/api/scans")).StatusCode.Should().Be(HttpStatusCode.TooManyRequests);
        (await client.PostAsync($"/api/scans/{Guid.NewGuid()}/cancel", null))
            .StatusCode.Should().Be(HttpStatusCode.NotFound);
    }

    [Fact]
    public async Task A_forged_forwarded_address_does_not_reset_the_limit()
    {
        await using var factory = await FactoryAsync(("RateLimiting:AuthPerMinutePerIp", "1"));
        var client = factory.CreateClient();

        client.DefaultRequestHeaders.Add("X-Forwarded-For", "203.0.113.1");
        await PostEmptyAsync(client, "/api/auth/login");

        client.DefaultRequestHeaders.Remove("X-Forwarded-For");
        client.DefaultRequestHeaders.Add("X-Forwarded-For", "203.0.113.2");

        (await PostEmptyAsync(client, "/api/auth/login")).StatusCode.Should().Be(HttpStatusCode.TooManyRequests);
    }

    [Theory]
    [InlineData("10.0.0.5", false)]
    [InlineData("198.51.100.7", true)]
    public async Task Forwarded_address_is_read_only_from_a_known_network(string connection, bool secondIsLimited)
    {
        await using var factory = await FactoryAsync(
            ("RateLimiting:AuthPerMinutePerIp", "1"),
            ("ForwardedHeaders:KnownNetworks:0", "10.0.0.0/8"));

        async Task<int> SendAsync(string forwardedFor)
        {
            var result = await factory.Server.SendAsync(context =>
            {
                context.Connection.RemoteIpAddress = IPAddress.Parse(connection);
                context.Request.Method = HttpMethods.Post;
                context.Request.Path = "/api/auth/login";
                context.Request.ContentType = "application/json";
                context.Request.Headers["X-Forwarded-For"] = forwardedFor;
                context.Request.Body = new MemoryStream("{}"u8.ToArray());
                context.Request.ContentLength = 2;
            });

            return result.Response.StatusCode;
        }

        await SendAsync("203.0.113.1");
        var second = await SendAsync("203.0.113.2");

        (second == StatusCodes.Status429TooManyRequests).Should().Be(secondIsLimited);
    }
}
