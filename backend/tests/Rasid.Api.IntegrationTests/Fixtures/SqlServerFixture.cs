using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Infrastructure.Persistence;
using Testcontainers.MsSql;

namespace Rasid.Api.IntegrationTests.Fixtures;

/// <summary>SQL Server 2022 حقيقي في container واحد مشترك. كل اختبار بياخد قاعدة جديدة ومعمولها migrate.</summary>
public sealed class SqlServerFixture : IAsyncLifetime
{
    private readonly MsSqlContainer _container = new MsSqlBuilder()
        .WithImage("mcr.microsoft.com/mssql/server:2022-latest")
        .Build();

    private readonly SemaphoreSlim _sharedLock = new(1, 1);
    private AuthApiFactory? _sharedApi;

    public Task InitializeAsync() => _container.StartAsync();

    public async Task DisposeAsync()
    {
        if (_sharedApi is not null)
        {
            await _sharedApi.DisposeAsync();
        }

        await _container.DisposeAsync();
    }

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

    /// <summary>host مشترك (Development، من غير seed) لاختبارات الـ API. كل اختبار بيستخدم إيميلات فريدة.</summary>
    public async Task<AuthApiFactory> GetSharedApiAsync()
    {
        await _sharedLock.WaitAsync();

        try
        {
            return _sharedApi ??= new AuthApiFactory(await CreateMigratedDatabaseAsync());
        }
        finally
        {
            _sharedLock.Release();
        }
    }

    public static AppDbContext CreateContext(string connectionString)
    {
        var options = new DbContextOptionsBuilder<AppDbContext>()
            .UseSqlServer(connectionString)
            .Options;

        return new AppDbContext(options);
    }
}
