using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using Rasid.Infrastructure.Persistence;
using Testcontainers.MsSql;

namespace Rasid.Api.IntegrationTests.Fixtures;

/// <summary>SQL Server 2022 حقيقي في container واحد مشترك. كل اختبار بياخد قاعدة جديدة ومعمولها migrate.</summary>
public sealed class SqlServerFixture : IAsyncLifetime
{
    private readonly MsSqlContainer _container = new MsSqlBuilder()
        .WithImage("mcr.microsoft.com/mssql/server:2022-latest")
        .Build();

    public Task InitializeAsync() => _container.StartAsync();

    public async Task DisposeAsync() => await _container.DisposeAsync();

    public async Task<string> CreateMigratedDatabaseAsync()
    {
        var connectionString = new SqlConnectionStringBuilder(_container.GetConnectionString())
        {
            InitialCatalog = $"rasid_{Guid.NewGuid():N}",
        }.ConnectionString;

        await using var context = CreateContext(connectionString);
        await context.Database.MigrateAsync();

        return connectionString;
    }

    public static AppDbContext CreateContext(string connectionString)
    {
        var options = new DbContextOptionsBuilder<AppDbContext>()
            .UseSqlServer(connectionString)
            .Options;

        return new AppDbContext(options);
    }
}
