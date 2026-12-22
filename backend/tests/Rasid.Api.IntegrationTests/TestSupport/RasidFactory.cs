using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace Rasid.Api.IntegrationTests.TestSupport;

/// <summary>host للاختبارات اللي مش بتلمس الـ DB (الـ health والـ Swagger والهيدرز).</summary>
public sealed class RasidFactory : WebApplicationFactory<Program>
{
    static RasidFactory() => TestHostDefaults.DisableConfigReload();

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Development");

        // قيم وهمية: الـ host محتاجها عشان يشتغل، والـ migration مقفولة فمفيش اتصال فعلي.
        builder.UseSetting("RASID_SQL_CONNECTION", "Server=127.0.0.1,1;Database=unused;Trusted_Connection=True;TrustServerCertificate=True");
        builder.UseSetting("RASID_JWT_SIGNING_KEY", new string('k', 32));
        builder.UseSetting("Database:MigrateOnStartup", "false");
        builder.UseSetting("Workers:Enabled", "false");

        builder.ConfigureTestServices(services =>
        {
            // Controllers تجريبية من مشروع الاختبارات.
            services.AddControllers().AddApplicationPart(typeof(RasidFactory).Assembly);
        });
    }
}
