using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

public sealed class TrendPersistenceTests : IClassFixture<SqlServerFixture>
{
    private static readonly DateTime Now = new(2026, 12, 25, 12, 0, 0, DateTimeKind.Utc);
    private static readonly DateOnly Day = new(2026, 12, 25);
    private static readonly string Hash = new('a', TrendIngestionLedger.DedupKeyLength);

    private readonly SqlServerFixture _fixture;

    public TrendPersistenceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    [Fact]
    public async Task The_four_tables_round_trip()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();

        await using (var db = SqlServerFixture.CreateContext(connection))
        {
            db.TrendIngestionLedger.Add(TrendIngestionLedger.Create("v1", Hash, Now));
            db.ScanTrendFacts.Add(ScanTrendFact.Create(Now, null, Verdict.Unsure, "xn--bcher-kva.de"));
            db.TrendDailyCategoryCounts.Add(TrendDailyCategoryCount.Create(Day, Category.Scam, 0));
            db.TrendDailyDomainCounts.Add(TrendDailyDomainCount.Create(Day, "example.com", 3));
            await db.SaveChangesAsync();
        }

        await using var read = SqlServerFixture.CreateContext(connection);
        var ledger = await read.TrendIngestionLedger.SingleAsync();
        ledger.DedupKey.Should().Be(Hash);
        ledger.CommittedAt.Should().Be(Now);
        var fact = await read.ScanTrendFacts.SingleAsync();
        fact.Day.Should().Be(Day);
        fact.Category.Should().BeNull();
        fact.Verdict.Should().Be(Verdict.Unsure);
        fact.Domain.Should().Be("xn--bcher-kva.de");
        (await read.TrendDailyCategoryCounts.SingleAsync()).Category.Should().Be(Category.Scam);
        (await read.TrendDailyDomainCounts.SingleAsync()).Count.Should().Be(3);
    }

    [Fact]
    public async Task A_dedup_key_is_unique_per_key_version()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();

        await using var db = SqlServerFixture.CreateContext(connection);
        db.TrendIngestionLedger.AddRange(
            TrendIngestionLedger.Create("v1", Hash, Now),
            TrendIngestionLedger.Create("v2", Hash, Now));
        await db.SaveChangesAsync();

        db.TrendIngestionLedger.Add(TrendIngestionLedger.Create("v1", Hash, Now));
        var act = () => db.SaveChangesAsync();

        await act.Should().ThrowAsync<DbUpdateException>();
    }

    [Theory]
    [InlineData(null)]
    [InlineData(Category.Scam)]
    public async Task A_day_has_one_row_per_category_including_unclassified(Category? category)
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();

        await using var db = SqlServerFixture.CreateContext(connection);
        db.TrendDailyCategoryCounts.Add(TrendDailyCategoryCount.Create(Day, category, 1));
        await db.SaveChangesAsync();

        db.TrendDailyCategoryCounts.Add(TrendDailyCategoryCount.Create(Day, category, 2));
        var act = () => db.SaveChangesAsync();

        await act.Should().ThrowAsync<DbUpdateException>();
    }

    [Fact]
    public async Task A_day_has_one_row_per_domain()
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();

        await using var db = SqlServerFixture.CreateContext(connection);
        db.TrendDailyDomainCounts.Add(TrendDailyDomainCount.Create(Day, "example.com", 1));
        await db.SaveChangesAsync();

        db.TrendDailyDomainCounts.Add(TrendDailyDomainCount.Create(Day, "example.com", 2));
        var act = () => db.SaveChangesAsync();

        await act.Should().ThrowAsync<DbUpdateException>();
    }

    [Theory]
    [InlineData("INSERT dbo.TrendDailyCategoryCounts ([Day], Category, [Count]) VALUES ('2026-12-25', N'Other', 1)")]
    [InlineData("INSERT dbo.TrendDailyCategoryCounts ([Day], Category, [Count]) VALUES ('2026-12-25', NULL, -1)")]
    [InlineData("INSERT dbo.TrendDailyDomainCounts ([Day], Domain, [Count]) VALUES ('2026-12-25', 'example.com', 0)")]
    public async Task The_database_rejects_bad_rows_from_the_pipelines(string sql)
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();

        await using var db = SqlServerFixture.CreateContext(connection);
        var act = () => db.Database.ExecuteSqlRawAsync(sql);

        await act.Should().ThrowAsync<SqlException>();
    }

    [Theory]
    [InlineData("TrendIngestionLedger", "Id,KeyVersion,DedupKey,CommittedAt")]
    [InlineData("ScanTrendFacts", "Id,Day,Category,Verdict,Domain")]
    [InlineData("TrendDailyCategoryCounts", "Id,Day,Category,Count")]
    [InlineData("TrendDailyDomainCounts", "Id,Day,Domain,Count")]
    public async Task Trend_tables_hold_no_identity(string table, string columns)
    {
        var connection = await _fixture.CreateMigratedDatabaseAsync();

        await using var db = SqlServerFixture.CreateContext(connection);
        var actual = await db.Database
            .SqlQueryRaw<string>("SELECT name AS Value FROM sys.columns WHERE object_id = OBJECT_ID({0})", table)
            .ToListAsync();

        actual.Should().BeEquivalentTo(columns.Split(','));
    }
}
