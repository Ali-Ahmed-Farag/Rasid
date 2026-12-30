using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Domain.Entities;

namespace Rasid.Api.IntegrationTests;

public sealed class UtcDateTimeTests : IClassFixture<SqlServerFixture>
{
    private readonly SqlServerFixture _fixture;

    public UtcDateTimeTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    [Fact]
    public async Task Dates_read_from_the_database_are_utc()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();
        var now = new DateTime(2026, 12, 27, 10, 0, 0, DateTimeKind.Utc);

        await using (var seed = SqlServerFixture.CreateContext(connection))
        {
            seed.Alerts.Add(Alert.Create("Title", "Details", now, now.AddHours(1), Guid.NewGuid(), now));
            await seed.SaveChangesAsync();
        }

        await using var db = SqlServerFixture.CreateContext(connection);
        var entity = await db.Alerts.AsNoTracking().SingleAsync();
        var projected = await db.Alerts.Select(x => new { x.StartsAt, x.EndsAt }).SingleAsync();

        entity.StartsAt.Should().Be(now);
        entity.StartsAt.Kind.Should().Be(DateTimeKind.Utc);
        entity.EndsAt!.Value.Kind.Should().Be(DateTimeKind.Utc);
        projected.StartsAt.Kind.Should().Be(DateTimeKind.Utc);
        projected.EndsAt!.Value.Kind.Should().Be(DateTimeKind.Utc);
    }

    [Fact]
    public async Task Every_date_in_the_model_has_the_converter()
    {
        await using var db = SqlServerFixture.CreateContext(await _fixture.CreateMigratedDatabaseAsync());

        var without = db.Model.GetEntityTypes()
            .SelectMany(entity => entity.GetProperties())
            .Where(p => (p.ClrType == typeof(DateTime) || p.ClrType == typeof(DateTime?))
                && p.GetValueConverter() is null)
            .Select(p => $"{p.DeclaringType.ShortName()}.{p.Name}");

        without.Should().BeEmpty();
    }
}
