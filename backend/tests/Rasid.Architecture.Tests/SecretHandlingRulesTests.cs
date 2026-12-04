using NetArchTest.Rules;

namespace Rasid.Architecture.Tests;

public class SecretHandlingRulesTests
{
    private const string ServicesNs = "Rasid.Infrastructure.Services";

    [Fact]
    public void Token_and_password_services_cannot_log()
    {
        // نتأكد إن الأنواع موجودة (عشان القاعدة ما تعدّيش وهي فاضية).
        Assemblies.Infrastructure.GetType($"{ServicesNs}.JwtTokenService").Should().NotBeNull();
        Assemblies.Infrastructure.GetType($"{ServicesNs}.PasswordService").Should().NotBeNull();

        var result = Types.InAssembly(Assemblies.Infrastructure)
            .That()
            .HaveName("JwtTokenService")
            .Or()
            .HaveName("PasswordService")
            .Should()
            .NotHaveDependencyOnAny("Microsoft.Extensions.Logging", "Serilog")
            .GetResult();

        result.IsSuccessful.Should().BeTrue(
            "failing types: {0}",
            string.Join(", ", result.FailingTypeNames ?? Array.Empty<string>()));
    }
}
