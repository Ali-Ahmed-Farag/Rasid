using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;

namespace Rasid.Api.IntegrationTests;

/// <summary>Regression: test hosts must not watch configuration files (flaky dispose in SeedTests).</summary>
[Collection(SqlServerCollection.Name)]
public class TestHostConfigurationTests
{
    private readonly SqlServerFixture _fixture;

    public TestHostConfigurationTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private static void AssertNoFileReload(IServiceProvider services)
    {
        var configuration = (IConfigurationRoot)services.GetRequiredService<IConfiguration>();
        var files = configuration.Providers.OfType<FileConfigurationProvider>().ToList();

        files.Should().NotBeEmpty();
        files.Should().OnlyContain(provider => !provider.Source.ReloadOnChange);
    }

    [Fact]
    public async Task RasidFactory_does_not_reload_configuration_files()
    {
        await using var factory = new RasidFactory();

        AssertNoFileReload(factory.Services);
    }

    [Fact]
    public async Task AuthApiFactory_does_not_reload_configuration_files()
    {
        await using var factory = new AuthApiFactory(await _fixture.CreateMigratedDatabaseAsync());

        AssertNoFileReload(factory.Services);
    }
}
