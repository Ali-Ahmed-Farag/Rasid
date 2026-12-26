using System.Text.RegularExpressions;
using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;

namespace Rasid.Api.IntegrationTests;

/// <summary>Runs the real db/init files the way sqlcmd does: variables replaced, batches split on GO.</summary>
public sealed class DbInitScriptTests : IClassFixture<SqlServerFixture>
{
    private const int PermissionDenied = 229;

    private readonly SqlServerFixture _fixture;

    public DbInitScriptTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    // Built at runtime so no literal looks like a secret.
    private static string NewPassword() => $"Aa1!{Guid.NewGuid():N}";

    private static string ScriptPath(string name)
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);

        while (dir is not null)
        {
            var candidate = Path.Combine(dir.FullName, "db", "init", name);
            if (File.Exists(candidate))
            {
                return candidate;
            }

            dir = dir.Parent;
        }

        throw new FileNotFoundException($"{name} was not found under any parent of the test output folder.");
    }

    private static string With(string connectionString, string database) =>
        new SqlConnectionStringBuilder(connectionString) { InitialCatalog = database }.ConnectionString;

    private static async Task RunScriptAsync(string master, string name, string database, string password = "")
    {
        var script = (await File.ReadAllTextAsync(ScriptPath(name)))
            .Replace("$(DatabaseName)", database, StringComparison.Ordinal)
            .Replace("$(PipelinesPassword)", password, StringComparison.Ordinal);

        await using var connection = new SqlConnection(master);
        await connection.OpenAsync();

        foreach (var batch in Regex.Split(script, @"^GO\r?$", RegexOptions.Multiline))
        {
            if (string.IsNullOrWhiteSpace(batch))
            {
                continue;
            }

            await using var command = new SqlCommand(batch, connection);
            await command.ExecuteNonQueryAsync();
        }
    }

    private static async Task<int> ScalarAsync(string connectionString, string sql)
    {
        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        await using var command = new SqlCommand(sql, connection);

        return Convert.ToInt32(await command.ExecuteScalarAsync() ?? 0);
    }

    private async Task<(string Master, string Database, string Admin)> NewDatabaseAsync()
    {
        var master = With(await _fixture.CreateMigratedDatabaseAsync(), "master");
        var database = $"rasid_init_{Guid.NewGuid():N}";

        await RunScriptAsync(master, "00-rcsi.sql", database);

        var admin = With(master, database);
        await using var context = SqlServerFixture.CreateContext(admin);
        await context.Database.MigrateAsync();

        return (master, database, admin);
    }

    private static string AsPipelines(string admin, string password) =>
        new SqlConnectionStringBuilder(admin)
        {
            UserID = "rasid_pipelines",
            Password = password,
            Pooling = false,
        }.ConnectionString;

    [Fact]
    public async Task Rcsi_is_on_and_the_script_can_run_again()
    {
        var (master, database, _) = await NewDatabaseAsync();

        await RunScriptAsync(master, "00-rcsi.sql", database);

        var on = await ScalarAsync(
            master,
            $"SELECT CAST(is_read_committed_snapshot_on AS int) FROM sys.databases WHERE name = N'{database}'");
        on.Should().Be(1);
    }

    [Fact]
    public async Task The_pipelines_login_reads_facts_and_writes_the_daily_counts()
    {
        var (master, database, admin) = await NewDatabaseAsync();
        var password = NewPassword();
        await RunScriptAsync(master, "01-pipelines-login.sql", database, password);
        var pipelines = AsPipelines(admin, password);

        (await ScalarAsync(pipelines, "SELECT COUNT(*) FROM dbo.ScanTrendFacts")).Should().Be(0);

        var rows = await ScalarAsync(
            pipelines,
            """
            INSERT dbo.TrendDailyCategoryCounts ([Day], Category, [Count]) VALUES ('2026-12-25', NULL, 1);
            UPDATE dbo.TrendDailyCategoryCounts SET [Count] = 2;
            INSERT dbo.TrendDailyDomainCounts ([Day], Domain, [Count]) VALUES ('2026-12-25', 'example.com', 1);
            UPDATE dbo.TrendDailyDomainCounts SET [Count] = 2;
            DECLARE @total int = (SELECT SUM([Count]) FROM dbo.TrendDailyCategoryCounts)
                + (SELECT SUM([Count]) FROM dbo.TrendDailyDomainCounts);
            DELETE dbo.TrendDailyCategoryCounts;
            DELETE dbo.TrendDailyDomainCounts;
            SELECT @total;
            """);
        rows.Should().Be(4);
    }

    [Theory]
    [InlineData("SELECT COUNT(*) FROM dbo.Reports")]
    [InlineData("SELECT COUNT(*) FROM dbo.Users")]
    [InlineData("SELECT COUNT(*) FROM dbo.Scans")]
    [InlineData("SELECT COUNT(*) FROM dbo.TrendIngestionLedger")]
    [InlineData("SELECT COUNT(*) FROM dbo.ScanJobs")]
    [InlineData("INSERT dbo.ScanTrendFacts ([Day], Verdict) VALUES ('2026-12-25', N'Unsure')")]
    [InlineData("DELETE dbo.ScanTrendFacts")]
    [InlineData("UPDATE dbo.ScanTrendFacts SET Verdict = N'Safe'")]
    public async Task The_pipelines_login_can_do_nothing_else(string sql)
    {
        var (master, database, admin) = await NewDatabaseAsync();
        var password = NewPassword();
        await RunScriptAsync(master, "01-pipelines-login.sql", database, password);

        var act = () => ScalarAsync(AsPipelines(admin, password), sql);

        (await act.Should().ThrowAsync<SqlException>()).Which.Number.Should().Be(PermissionDenied);
    }

    [Fact]
    public async Task Running_the_login_script_again_changes_the_password()
    {
        var (master, database, admin) = await NewDatabaseAsync();
        var first = NewPassword();
        var second = NewPassword();

        await RunScriptAsync(master, "01-pipelines-login.sql", database, first);
        await RunScriptAsync(master, "01-pipelines-login.sql", database, second);

        (await ScalarAsync(AsPipelines(admin, second), "SELECT 1")).Should().Be(1);
        var old = () => ScalarAsync(AsPipelines(admin, first), "SELECT 1");
        await old.Should().ThrowAsync<SqlException>();
    }
}
