using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Domain.Entities;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public class PersistenceTests
{
    private static readonly DateTime Now = new(2026, 12, 2, 10, 0, 0, DateTimeKind.Utc);

    private readonly SqlServerFixture _fixture;

    public PersistenceTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private static async Task<List<string>> QueryStringsAsync(string connectionString, string sql, params object[] parameters)
    {
        await using var context = SqlServerFixture.CreateContext(connectionString);
        return await context.Database.SqlQueryRaw<string>(sql, parameters).ToListAsync();
    }

    [Fact]
    public async Task Migration_applies_on_an_empty_server_and_leaves_nothing_pending()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        await using var context = SqlServerFixture.CreateContext(connectionString);

        (await context.Database.GetAppliedMigrationsAsync()).Should().NotBeEmpty();
        (await context.Database.GetPendingMigrationsAsync()).Should().BeEmpty();
    }

    [Fact]
    public async Task Schema_has_the_identity_tables()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        var tables = await QueryStringsAsync(
            connectionString,
            "SELECT TABLE_NAME AS Value FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'");

        tables.Should().Contain(new[] { "Users", "RefreshTokens", "AuditLogs" });
    }

    [Theory]
    [InlineData("Users", "Email", "nvarchar(256)")]
    [InlineData("Users", "Role", "nvarchar(20)")]
    [InlineData("RefreshTokens", "TokenHash", "char(64)")]
    [InlineData("AuditLogs", "Action", "nvarchar(50)")]
    public async Task Column_types_match_the_reference_schema(string table, string column, string expected)
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        var types = await QueryStringsAsync(
            connectionString,
            "SELECT DATA_TYPE + '(' + CAST(CHARACTER_MAXIMUM_LENGTH AS varchar(10)) + ')' AS Value "
            + "FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = @table AND COLUMN_NAME = @column",
            new SqlParameter("table", table),
            new SqlParameter("column", column));

        types.Should().ContainSingle().Which.Should().Be(expected);
    }

    [Fact]
    public async Task Email_is_unique()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();
        await using var context = SqlServerFixture.CreateContext(connectionString);
        context.Users.Add(User.Create("ali@example.com", "Ali", "hash", Now));
        context.Users.Add(User.Create("ALI@example.com", "Ali 2", "hash", Now));

        var act = () => context.SaveChangesAsync();

        await act.Should().ThrowAsync<DbUpdateException>();
    }

    [Fact]
    public async Task Refresh_token_hash_is_unique()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();
        await using var context = SqlServerFixture.CreateContext(connectionString);
        var user = User.Create("ali@example.com", "Ali", "hash", Now);
        context.Users.Add(user);
        var hash = new string('a', 64);
        context.RefreshTokens.Add(RefreshToken.Create(user.Id, Guid.NewGuid(), hash, null, Now));
        context.RefreshTokens.Add(RefreshToken.Create(user.Id, Guid.NewGuid(), hash, null, Now));

        var act = () => context.SaveChangesAsync();

        await act.Should().ThrowAsync<DbUpdateException>();
    }

    [Fact]
    public async Task Deleting_a_user_cascades_to_refresh_tokens_but_keeps_audit_logs()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        await using (var seed = SqlServerFixture.CreateContext(connectionString))
        {
            var user = User.Create("ali@example.com", "Ali", "hash", Now);
            seed.Users.Add(user);
            seed.RefreshTokens.Add(RefreshToken.Create(user.Id, Guid.NewGuid(), new string('a', 64), null, Now));
            seed.AuditLogs.Add(AuditLog.Create(user.Id, "role.change", "User", user.Id.ToString(), Now));
            await seed.SaveChangesAsync();
        }

        await using (var delete = SqlServerFixture.CreateContext(connectionString))
        {
            delete.Users.Remove(await delete.Users.SingleAsync());
            await delete.SaveChangesAsync();
        }

        await using var check = SqlServerFixture.CreateContext(connectionString);
        (await check.Users.CountAsync()).Should().Be(0);
        (await check.RefreshTokens.CountAsync()).Should().Be(0);
        (await check.AuditLogs.CountAsync()).Should().Be(1);
    }

    [Fact]
    public async Task Role_and_status_are_stored_as_text()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        await using (var seed = SqlServerFixture.CreateContext(connectionString))
        {
            seed.Users.Add(User.Create("ali@example.com", "Ali", "hash", Now));
            await seed.SaveChangesAsync();
        }

        (await QueryStringsAsync(connectionString, "SELECT Role AS Value FROM Users"))
            .Should().ContainSingle().Which.Should().Be("User");
        (await QueryStringsAsync(connectionString, "SELECT Status AS Value FROM Users"))
            .Should().ContainSingle().Which.Should().Be("Active");
    }

    [Fact]
    public async Task Check_constraint_rejects_an_unknown_role()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();
        await using var context = SqlServerFixture.CreateContext(connectionString);

        var act = () => context.Database.ExecuteSqlRawAsync(
            "INSERT INTO Users (Id, Email, DisplayName, PasswordHash, Role, Status, CreatedAt) "
            + "VALUES (NEWID(), N'x@y.com', N'X', N'h', N'Hacker', N'Active', SYSUTCDATETIME())");

        await act.Should().ThrowAsync<Exception>().WithMessage("*CK_Users_Role*");
    }

    [Fact]
    public async Task Indexes_exist_with_the_expected_uniqueness()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();

        var unique = await QueryStringsAsync(
            connectionString,
            "SELECT i.name AS Value FROM sys.indexes i "
            + "WHERE i.is_unique = 1 AND i.is_primary_key = 0 AND i.name IS NOT NULL");
        var nonUnique = await QueryStringsAsync(
            connectionString,
            "SELECT i.name AS Value FROM sys.indexes i WHERE i.is_unique = 0 AND i.type = 2 AND i.name IS NOT NULL");

        unique.Should().Contain(new[] { "IX_Users_Email", "IX_RefreshTokens_TokenHash" });
        nonUnique.Should().Contain(new[] { "IX_RefreshTokens_UserId_SessionId", "IX_AuditLogs_Action_CreatedAt" });
    }

    [Fact]
    public async Task Audit_log_index_sorts_created_at_descending()
    {
        var connectionString = await _fixture.CreateMigratedDatabaseAsync();
        await using var context = SqlServerFixture.CreateContext(connectionString);

        var descending = await context.Database.SqlQueryRaw<bool>(
            "SELECT CAST(ic.is_descending_key AS bit) AS Value FROM sys.indexes i "
            + "JOIN sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id "
            + "JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id "
            + "WHERE i.name = 'IX_AuditLogs_Action_CreatedAt' AND c.name = 'CreatedAt'").ToListAsync();

        descending.Should().ContainSingle().Which.Should().BeTrue();
    }
}
