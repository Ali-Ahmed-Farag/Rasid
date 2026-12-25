using System.Net;
using System.Net.Http.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Interfaces;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

/// <summary>الـ seed (BD-75): الـ Admin في أي بيئة غير Production، وحسابات التطوير في Development بس.</summary>
[Collection(SqlServerCollection.Name)]
public class SeedTests
{
    private const string AdminEmail = "seed-admin@example.com";
    private const string AdminPassword = "Adm1nPassw0rd";
    private const string DevPassword = "Dev1Passw0rd";
    private const string DevUserEmail = "user@rasid.local";
    private const string DevReviewerEmail = "reviewer@rasid.local";

    private static readonly IReadOnlyDictionary<string, string?> SeedSettings = new Dictionary<string, string?>
    {
        ["RASID_SEED_ADMIN_EMAIL"] = AdminEmail,
        ["RASID_SEED_ADMIN_PASSWORD"] = AdminPassword,
        ["RASID_SEED_DEV_PASSWORD"] = DevPassword,
    };

    private readonly SqlServerFixture _fixture;

    public SeedTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<AuthApiFactory> NewFactoryAsync(string environment) =>
        new(await _fixture.CreateMigratedDatabaseAsync(), environment, SeedSettings);

    // Production refuses to start without PII patterns (D13), so a Production host needs a valid path.
    private async Task<AuthApiFactory> NewProductionFactoryAsync()
    {
        var settings = new Dictionary<string, string?>(SeedSettings)
        {
            ["RASID_PII_PATTERNS_PATH"] = PiiTestPaths.PatternsPath,
        };

        return new(await _fixture.CreateMigratedDatabaseAsync(), "Production", settings);
    }

    private static async Task<string?> RoleOfAsync(HttpClient client, string email, string password)
    {
        var response = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, password));

        if (response.StatusCode != HttpStatusCode.OK)
        {
            return null;
        }

        return (await response.Content.ReadFromJsonAsync<AuthResponse>())!.User.Role;
    }

    private static async Task<int> CountUsersAsync(AuthApiFactory factory)
    {
        using var scope = factory.Services.CreateScope();

        return await scope.ServiceProvider.GetRequiredService<IAppDbContext>().Users.CountAsync();
    }

    [Fact]
    public async Task Development_seeds_the_admin_and_the_dev_accounts()
    {
        await using var factory = await NewFactoryAsync("Development");
        var client = factory.CreateClient();

        (await RoleOfAsync(client, AdminEmail, AdminPassword)).Should().Be(nameof(UserRole.Admin));
        (await RoleOfAsync(client, DevUserEmail, DevPassword)).Should().Be(nameof(UserRole.User));
        (await RoleOfAsync(client, DevReviewerEmail, DevPassword)).Should().Be(nameof(UserRole.Reviewer));
    }

    [Fact]
    public async Task Staging_seeds_the_admin_but_not_the_dev_accounts()
    {
        await using var factory = await NewFactoryAsync("Staging");
        var client = factory.CreateClient();

        (await RoleOfAsync(client, AdminEmail, AdminPassword)).Should().Be(nameof(UserRole.Admin));
        (await RoleOfAsync(client, DevUserEmail, DevPassword)).Should().BeNull();
        (await RoleOfAsync(client, DevReviewerEmail, DevPassword)).Should().BeNull();
    }

    [Fact]
    public async Task Production_never_seeds_anything()
    {
        await using var factory = await NewProductionFactoryAsync();
        var client = factory.CreateClient();

        (await RoleOfAsync(client, AdminEmail, AdminPassword)).Should().BeNull();
        (await CountUsersAsync(factory)).Should().Be(0);
    }

    [Fact]
    public async Task Production_refuses_to_start_without_pii_patterns()
    {
        // قيمة فاضية صراحةً عشان متغير البيئة على الجهاز (لو موجود) ما يأثرش على الاختبار.
        var settings = new Dictionary<string, string?>(SeedSettings)
        {
            ["RASID_PII_PATTERNS_PATH"] = string.Empty,
        };

        await using var factory = new AuthApiFactory(await _fixture.CreateMigratedDatabaseAsync(), "Production", settings);

        var act = () => factory.CreateClient();

        act.Should().Throw<InvalidOperationException>()
            .WithMessage("*PII patterns could not be loaded*");
    }

    [Fact]
    public async Task Production_refuses_to_start_without_trend_keys()
    {
        var settings = new Dictionary<string, string?>(SeedSettings)
        {
            ["RASID_PII_PATTERNS_PATH"] = PiiTestPaths.PatternsPath,
            ["RASID_TREND_HMAC_CURRENT"] = string.Empty,
        };

        await using var factory = new AuthApiFactory(await _fixture.CreateMigratedDatabaseAsync(), "Production", settings);

        var act = () => factory.CreateClient();

        act.Should().Throw<InvalidOperationException>()
            .WithMessage("*Trend keys could not be used*");
    }

    [Fact]
    public async Task Development_starts_without_pii_patterns()
    {
        await using var factory = await NewFactoryAsync("Development");

        var act = () => factory.CreateClient();

        act.Should().NotThrow();
    }

    [Fact]
    public async Task Seeding_twice_does_not_create_duplicates()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        await using (var first = new AuthApiFactory(connectionString, "Development", SeedSettings))
        {
            _ = first.CreateClient();
        }

        await using var second = new AuthApiFactory(connectionString, "Development", SeedSettings);
        _ = second.CreateClient();

        (await CountUsersAsync(second)).Should().Be(3); // admin + user + reviewer
    }
}
