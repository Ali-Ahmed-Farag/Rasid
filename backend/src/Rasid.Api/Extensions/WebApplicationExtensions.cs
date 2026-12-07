using Microsoft.EntityFrameworkCore;
using Rasid.Infrastructure.Persistence;

namespace Rasid.Api.Extensions;

public static class WebApplicationExtensions
{
    /// <summary>
    /// الـ migrations عند البدء (إلا لو Database:MigrateOnStartup=false). الـ seed (BD-75):
    /// مش بيشتغل في Production، والـ Admin في أي بيئة تانية، وحسابات التطوير في Development بس.
    /// </summary>
    public static async Task MigrateAndSeedAsync(this WebApplication app)
    {
        if (!app.Configuration.GetValue("Database:MigrateOnStartup", true))
        {
            return;
        }

        using var scope = app.Services.CreateScope();

        await scope.ServiceProvider.GetRequiredService<AppDbContext>().Database.MigrateAsync();

        if (app.Environment.IsProduction())
        {
            return;
        }

        await scope.ServiceProvider.GetRequiredService<DbSeeder>().SeedAsync(app.Environment.IsDevelopment());
    }
}
