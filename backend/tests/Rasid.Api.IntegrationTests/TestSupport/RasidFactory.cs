using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace Rasid.Api.IntegrationTests.TestSupport;

public sealed class RasidFactory : WebApplicationFactory<Program>
{
    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Development");

        builder.ConfigureTestServices(services =>
        {
            // Controllers تجريبية من مشروع الاختبارات (الـ Api نفسه لسه مفيهوش Controllers).
            services.AddControllers().AddApplicationPart(typeof(RasidFactory).Assembly);
        });
    }
}
