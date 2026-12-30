using Microsoft.AspNetCore.Hosting;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Options;

namespace Rasid.Api.IntegrationTests;

public sealed class PiiPathTests
{
    [Fact]
    public async Task A_relative_patterns_path_starts_at_the_application_folder()
    {
        await using var baseFactory = new RasidFactory();
        await using var factory = baseFactory.WithWebHostBuilder(builder =>
            builder.UseSetting("RASID_PII_PATTERNS_PATH", "contracts/pii/patterns.json"));

        var path = factory.Services.GetRequiredService<IOptions<PiiOptions>>().Value.PatternsPath;

        path.Should().Be(Path.GetFullPath("contracts/pii/patterns.json", AppContext.BaseDirectory));
        File.Exists(path).Should().BeTrue("the patterns are copied next to the application");
    }
}
