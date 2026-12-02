using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Design;

namespace Rasid.Infrastructure.Persistence;

/// <summary>
/// لـ dotnet ef بس (وقت التصميم). توليد الـ migrations مش بيفتح اتصال فعلي،
/// فالقيمة الافتراضية مجرد placeholder من غير أي سر.
/// </summary>
public sealed class AppDbContextFactory : IDesignTimeDbContextFactory<AppDbContext>
{
    private const string FallbackConnection =
        "Server=.;Database=rasid_design;Trusted_Connection=True;TrustServerCertificate=True";

    public AppDbContext CreateDbContext(string[] args)
    {
        var connection = Environment.GetEnvironmentVariable("RASID_SQL_CONNECTION") ?? FallbackConnection;

        var options = new DbContextOptionsBuilder<AppDbContext>()
            .UseSqlServer(connection)
            .Options;

        return new AppDbContext(options);
    }
}
