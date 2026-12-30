using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public sealed class DevicesApiTests
{
    private const string Password = "Passw0rdX";
    private const string Url = "/api/devices";

    private readonly SqlServerFixture _fixture;

    public DevicesApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private sealed record Session(HttpClient Client, Guid UserId, string RefreshToken);

    private async Task<AuthApiFactory> FactoryAsync() => new(await _fixture.CreateMigratedDatabaseAsync());

    private static async Task<Session> SignInAsync(AuthApiFactory factory, UserRole role = UserRole.User)
    {
        var email = $"{Guid.NewGuid():N}@example.com";
        Guid id;

        using (var scope = factory.Services.CreateScope())
        {
            var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
            var passwords = scope.ServiceProvider.GetRequiredService<IPasswordService>();
            var user = User.CreateWithRole(email, "Test", passwords.Hash(Password), role, DateTime.UtcNow);
            db.Users.Add(user);
            await db.SaveChangesAsync();
            id = user.Id;
        }

        var client = factory.CreateClient();
        var body = await JsonAsync(await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, Password)));
        client.DefaultRequestHeaders.Authorization =
            new AuthenticationHeaderValue("Bearer", body.GetProperty("accessToken").GetString());

        return new Session(client, id, body.GetProperty("refreshToken").GetString()!);
    }

    private static async Task<JsonElement> JsonAsync(HttpResponseMessage response) =>
        await response.Content.ReadFromJsonAsync<JsonElement>();

    private static async Task<JsonElement> RegisterAsync(Session session, string token)
    {
        var response = await session.Client.PostAsJsonAsync(Url, new { platform = "Android", token });
        response.StatusCode.Should().Be(HttpStatusCode.Created);

        return await JsonAsync(response);
    }

    private static async Task<(Guid UserId, string Token)[]> DevicesAsync(AuthApiFactory factory)
    {
        using var scope = factory.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
        var devices = await db.Devices.AsNoTracking().ToListAsync();

        return devices.Select(x => (x.UserId, x.Token)).ToArray();
    }

    [Fact]
    public async Task Registering_again_keeps_one_device_and_another_user_takes_it_over()
    {
        await using var factory = await FactoryAsync();
        var first = await SignInAsync(factory);
        var second = await SignInAsync(factory);

        var created = await RegisterAsync(first, "token-1");
        var again = await RegisterAsync(first, "token-1");
        var moved = await RegisterAsync(second, "token-1");

        created.EnumerateObject().Select(x => x.Name).Should().BeEquivalentTo("id", "registeredAt");
        again.GetProperty("id").GetGuid().Should().Be(created.GetProperty("id").GetGuid());
        again.GetProperty("registeredAt").GetDateTime().Should()
            .BeOnOrAfter(created.GetProperty("registeredAt").GetDateTime());
        moved.GetProperty("id").GetGuid().Should().Be(created.GetProperty("id").GetGuid());
        (await DevicesAsync(factory)).Should().Equal((second.UserId, "token-1"));
    }

    [Fact]
    public async Task Tokens_that_differ_only_by_case_are_two_devices()
    {
        await using var factory = await FactoryAsync();
        var session = await SignInAsync(factory);

        await RegisterAsync(session, "abc");
        await RegisterAsync(session, "ABC");

        (await DevicesAsync(factory)).Should().HaveCount(2);
    }

    [Theory]
    [InlineData("Ios", "token")]
    [InlineData("android", "token")]
    [InlineData("Android", "")]
    [InlineData("Android", "to ken")]
    [InlineData(null, "token")]
    [InlineData("Android", null)]
    public async Task An_invalid_device_is_400(string? platform, string? token)
    {
        await using var factory = await FactoryAsync();
        var session = await SignInAsync(factory);

        var response = await session.Client.PostAsJsonAsync(Url, new { platform, token });

        response.StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }

    [Theory]
    [InlineData(UserRole.Reviewer)]
    [InlineData(UserRole.Admin)]
    public async Task Only_users_register_devices(UserRole role)
    {
        await using var factory = await FactoryAsync();
        var session = await SignInAsync(factory, role);
        var body = new { platform = "Android", token = "token" };

        (await factory.CreateClient().PostAsJsonAsync(Url, body)).StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        (await session.Client.PostAsJsonAsync(Url, body)).StatusCode.Should().Be(HttpStatusCode.Forbidden);
    }

    [Fact]
    public async Task Logout_removes_only_the_users_own_device()
    {
        await using var factory = await FactoryAsync();
        var first = await SignInAsync(factory);
        var second = await SignInAsync(factory);
        var own = (await RegisterAsync(first, "own")).GetProperty("id").GetGuid();
        var other = (await RegisterAsync(second, "other")).GetProperty("id").GetGuid();

        (await first.Client.PostAsJsonAsync(
                "/api/auth/logout", new { refreshToken = first.RefreshToken, deviceId = other }))
            .StatusCode.Should().Be(HttpStatusCode.NoContent);
        (await DevicesAsync(factory)).Should().HaveCount(2);

        (await first.Client.PostAsJsonAsync(
                "/api/auth/logout", new { refreshToken = first.RefreshToken, deviceId = own }))
            .StatusCode.Should().Be(HttpStatusCode.NoContent);
        (await DevicesAsync(factory)).Should().Equal((second.UserId, "other"));
    }

    [Fact]
    public async Task Deleting_the_account_removes_and_counts_its_devices()
    {
        await using var factory = await FactoryAsync();
        var first = await SignInAsync(factory);
        var second = await SignInAsync(factory);
        await RegisterAsync(first, "first-1");
        await RegisterAsync(first, "first-2");
        await RegisterAsync(second, "second");

        using var request = new HttpRequestMessage(HttpMethod.Delete, "/api/users/me/data")
        {
            Content = JsonContent.Create(new { confirmation = true }),
        };
        var response = await first.Client.SendAsync(request);

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        (await JsonAsync(response)).GetProperty("deletedCounts").GetProperty("devices").GetInt32().Should().Be(2);
        (await DevicesAsync(factory)).Should().Equal((second.UserId, "second"));
    }
}
