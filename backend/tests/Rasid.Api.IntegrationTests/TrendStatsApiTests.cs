using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

public sealed class TrendStatsApiTests : IClassFixture<SqlServerFixture>
{
    private const string Password = "Passw0rdX";
    private const string Url = "/api/admin/stats/trends";
    private const string Period = Url + "?from=2026-11-01&to=2026-11-30";

    private readonly SqlServerFixture _fixture;

    public TrendStatsApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private async Task<AuthApiFactory> FactoryAsync(string? minK = null)
    {
        var settings = new Dictionary<string, string?> { ["RASID_TRENDS_MIN_K"] = minK ?? "5" };

        return new(await _fixture.CreateMigratedDatabaseAsync(), settings: settings);
    }

    private static async Task<HttpClient> ClientAsync(AuthApiFactory factory, UserRole role)
    {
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
        var body = await login.Content.ReadFromJsonAsync<JsonElement>();
        client.DefaultRequestHeaders.Authorization =
            new AuthenticationHeaderValue("Bearer", body.GetProperty("accessToken").GetString());

        return client;
    }

    private static async Task SeedAsync(AuthApiFactory factory)
    {
        var first = new DateOnly(2026, 11, 1);
        var third = new DateOnly(2026, 11, 3);
        var outside = new DateOnly(2026, 12, 1);

        using var scope = factory.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
        db.TrendDailyCategoryCounts.AddRange(
            TrendDailyCategoryCount.Create(third, Category.Scam, 4),
            TrendDailyCategoryCount.Create(first, Category.Scam, 2),
            TrendDailyCategoryCount.Create(first, Category.Normal, 3),
            TrendDailyCategoryCount.Create(first, null, 1),
            TrendDailyCategoryCount.Create(outside, Category.Scam, 100));
        db.TrendDailyDomainCounts.AddRange(
            TrendDailyDomainCount.Create(first, "split.example", 3),
            TrendDailyDomainCount.Create(third, "split.example", 2),
            TrendDailyDomainCount.Create(first, "top.example", 9),
            TrendDailyDomainCount.Create(first, "rare.example", 4),
            TrendDailyDomainCount.Create(outside, "rare.example", 100));
        await db.SaveChangesAsync();
    }

    private static int[] Counts(JsonElement array) =>
        array.EnumerateArray().Select(x => x.GetProperty("count").GetInt32()).ToArray();

    private static string?[] Texts(JsonElement array, string name) =>
        array.EnumerateArray().Select(x => x.GetProperty(name).GetString()).ToArray();

    [Fact]
    public async Task A_reviewer_gets_totals_that_add_up()
    {
        await using var factory = await FactoryAsync();
        await SeedAsync(factory);
        var reviewer = await ClientAsync(factory, UserRole.Reviewer);

        var body = await reviewer.GetFromJsonAsync<JsonElement>(Period);

        body.GetProperty("from").GetString().Should().Be("2026-11-01");
        body.GetProperty("to").GetString().Should().Be("2026-11-30");
        Texts(body.GetProperty("byCategory"), "category").Should().Equal("Scam", "Misinformation", "Normal");
        Counts(body.GetProperty("byCategory")).Should().Equal(6, 0, 3);
        body.GetProperty("unclassifiedCount").GetInt32().Should().Be(1);
        Texts(body.GetProperty("byDay"), "date").Should().Equal("2026-11-01", "2026-11-03");
        Counts(body.GetProperty("byDay")).Should().Equal(6, 4);
        Texts(body.GetProperty("topDomains"), "domain").Should().Equal("top.example", "split.example");
        Counts(body.GetProperty("topDomains")).Should().Equal(9, 5);
    }

    [Fact]
    public async Task A_lower_k_shows_more_domains()
    {
        await using var factory = await FactoryAsync("3");
        await SeedAsync(factory);
        var reviewer = await ClientAsync(factory, UserRole.Reviewer);

        var body = await reviewer.GetFromJsonAsync<JsonElement>(Period);

        Texts(body.GetProperty("topDomains"), "domain")
            .Should().Equal("top.example", "split.example", "rare.example");
    }

    [Fact]
    public async Task Without_data_or_dates_the_last_30_days_are_empty()
    {
        await using var factory = await FactoryAsync();
        var reviewer = await ClientAsync(factory, UserRole.Reviewer);

        var body = await reviewer.GetFromJsonAsync<JsonElement>(Url);

        var from = DateOnly.Parse(body.GetProperty("from").GetString()!);
        var to = DateOnly.Parse(body.GetProperty("to").GetString()!);
        (to.DayNumber - from.DayNumber).Should().Be(29);
        Counts(body.GetProperty("byCategory")).Should().Equal(0, 0, 0);
        body.GetProperty("unclassifiedCount").GetInt32().Should().Be(0);
        body.GetProperty("topDomains").GetArrayLength().Should().Be(0);
        body.GetProperty("byDay").GetArrayLength().Should().Be(0);
    }

    [Theory]
    [InlineData("?from=2026-11-02&to=2026-11-01", "from")]
    [InlineData("?from=2025-11-30&to=2026-12-01", "to")]
    [InlineData("?from=not-a-date", "from")]
    public async Task A_bad_period_is_a_validation_error(string query, string field)
    {
        await using var factory = await FactoryAsync();
        var reviewer = await ClientAsync(factory, UserRole.Reviewer);

        var response = await reviewer.GetAsync(Url + query);

        response.StatusCode.Should().Be(HttpStatusCode.BadRequest);
        var body = await response.Content.ReadFromJsonAsync<JsonElement>();
        body.GetProperty("details")[0].GetProperty("field").GetString().Should().Be(field);
    }

    [Theory]
    [InlineData(UserRole.User)]
    [InlineData(UserRole.Admin)]
    public async Task Only_a_reviewer_may_read_the_trends(UserRole role)
    {
        await using var factory = await FactoryAsync();
        var client = await ClientAsync(factory, role);

        (await client.GetAsync(Url)).StatusCode.Should().Be(HttpStatusCode.Forbidden);
        (await factory.CreateClient().GetAsync(Url)).StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    [Theory]
    [InlineData("2")]
    [InlineData("five")]
    public async Task The_host_refuses_to_start_with_a_bad_k(string minK)
    {
        await using var factory = await FactoryAsync(minK);

        var act = () => factory.CreateClient();

        act.Should().Throw<InvalidOperationException>().WithMessage("*RASID_TRENDS_MIN_K*");
    }
}
