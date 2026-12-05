using NetArchTest.Rules;

namespace Rasid.Architecture.Tests;

public class SecretHandlingRulesTests
{
    private const string InfrastructureServicesNs = "Rasid.Infrastructure.Services";
    private const string ApplicationServicesNs = "Rasid.Application.Services";

    private static void AssertRule(TestResult result) =>
        result.IsSuccessful.Should().BeTrue(
            "failing types: {0}",
            string.Join(", ", result.FailingTypeNames ?? Array.Empty<string>()));

    [Fact]
    public void Token_and_password_services_cannot_log()
    {
        // نتأكد إن الأنواع موجودة (عشان القاعدة ما تعدّيش وهي فاضية).
        Assemblies.Infrastructure.GetType($"{InfrastructureServicesNs}.JwtTokenService").Should().NotBeNull();
        Assemblies.Infrastructure.GetType($"{InfrastructureServicesNs}.PasswordService").Should().NotBeNull();

        var result = Types.InAssembly(Assemblies.Infrastructure)
            .That()
            .HaveName("JwtTokenService")
            .Or()
            .HaveName("PasswordService")
            .Should()
            .NotHaveDependencyOnAny("Microsoft.Extensions.Logging", "Serilog")
            .GetResult();

        AssertRule(result);
    }

    [Fact]
    public void Auth_service_and_audit_logger_cannot_log()
    {
        Assemblies.Application.GetType($"{ApplicationServicesNs}.AuthService").Should().NotBeNull();
        Assemblies.Application.GetType($"{ApplicationServicesNs}.AuditLogger").Should().NotBeNull();

        var result = Types.InAssembly(Assemblies.Application)
            .That()
            .HaveName("AuthService")
            .Or()
            .HaveName("AuditLogger")
            .Should()
            .NotHaveDependencyOnAny("Microsoft.Extensions.Logging", "Serilog")
            .GetResult();

        AssertRule(result);
    }
}
