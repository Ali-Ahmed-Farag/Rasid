using System.Reflection;
using NetArchTest.Rules;

namespace Rasid.Architecture.Tests;

public class DependencyRulesTests
{
    private const string ApplicationNs = "Rasid.Application";
    private const string InfrastructureNs = "Rasid.Infrastructure";
    private const string ApiNs = "Rasid.Api";
    private const string EfCoreNs = "Microsoft.EntityFrameworkCore";
    private const string EfCoreSqlServer = "Microsoft.EntityFrameworkCore.SqlServer";
    private const string EfCoreRelational = "Microsoft.EntityFrameworkCore.Relational";
    private const string AspNetCoreNs = "Microsoft.AspNetCore";

    private static void AssertRule(TestResult result) =>
        result.IsSuccessful.Should().BeTrue(
            "failing types: {0}",
            string.Join(", ", result.FailingTypeNames ?? Array.Empty<string>()));

    // ---------- Domain: بلا أي references ----------

    [Fact]
    public void Domain_references_nothing_except_the_base_class_library()
    {
        var offenders = Assemblies.ReferencedNames(Assemblies.Domain)
            .Where(n => !n.StartsWith("System", StringComparison.Ordinal)
                        && n != "netstandard"
                        && n != "mscorlib")
            .ToArray();

        offenders.Should().BeEmpty();
    }

    [Fact]
    public void Domain_types_do_not_depend_on_outer_layers_or_frameworks()
    {
        var result = Types.InAssembly(Assemblies.Domain)
            .Should()
            .NotHaveDependencyOnAny(ApplicationNs, InfrastructureNs, ApiNs, EfCoreNs, AspNetCoreNs)
            .GetResult();

        AssertRule(result);
    }

    // ---------- Application: Domain + EF Core الأساسي فقط (BD-09) ----------

    // الفحص على مراجع الـ assembly مش الـ namespaces: دوال الـ raw SQL
    // (ExecuteSqlAsync / FromSql) في namespace Microsoft.EntityFrameworkCore
    // لكن في assembly الـ Relational، فالـ namespace لوحده ما يمسكهاش.
    [Fact]
    public void Application_does_not_reference_outer_layers_the_provider_or_web()
    {
        var offenders = Assemblies.ReferencedNames(Assemblies.Application)
            .Where(n => n == InfrastructureNs
                        || n == ApiNs
                        || n == EfCoreSqlServer
                        || n == EfCoreRelational
                        || n.StartsWith(AspNetCoreNs, StringComparison.Ordinal))
            .ToArray();

        offenders.Should().BeEmpty();
    }

    [Fact]
    public void Application_references_EfCore_because_IAppDbContext_exposes_DbSet()
    {
        Assemblies.ReferencedNames(Assemblies.Application).Should().Contain(EfCoreNs);
    }

    [Fact]
    public void Application_types_do_not_depend_on_outer_layers_the_provider_or_web()
    {
        var result = Types.InAssembly(Assemblies.Application)
            .Should()
            .NotHaveDependencyOnAny(InfrastructureNs, ApiNs, EfCoreSqlServer, AspNetCoreNs)
            .GetResult();

        AssertRule(result);
    }

    // ---------- Infrastructure: ما يعرفش Api ----------

    [Fact]
    public void Infrastructure_does_not_depend_on_Api()
    {
        var typeResult = Types.InAssembly(Assemblies.Infrastructure)
            .Should()
            .NotHaveDependencyOn(ApiNs)
            .GetResult();

        AssertRule(typeResult);

        Assemblies.ReferencedNames(Assemblies.Infrastructure)
            .Should().NotContain(ApiNs);
    }

    // ---------- Api: ما يعرفش Infrastructure إلا في الـ DI ----------

    [Fact]
    public void Api_does_not_depend_on_Infrastructure_outside_Extensions()
    {
        var result = Types.InAssembly(Assemblies.Api)
            .That()
            .ResideInNamespaceStartingWith(ApiNs)
            .And()
            .DoNotResideInNamespaceStartingWith("Rasid.Api.Extensions")
            .Should()
            .NotHaveDependencyOn(InfrastructureNs)
            .GetResult();

        AssertRule(result);
    }

    // ---------- Controllers: ما تستخدمش IAppDbContext مباشرة ----------

    [Fact]
    public void Controllers_do_not_use_the_db_context_directly()
    {
        const BindingFlags all = BindingFlags.Public | BindingFlags.NonPublic
                                 | BindingFlags.Instance | BindingFlags.Static
                                 | BindingFlags.DeclaredOnly;

        static bool IsDbContext(Type t) =>
            t.Name == "IAppDbContext"
            || (t.FullName?.StartsWith("Microsoft.EntityFrameworkCore", StringComparison.Ordinal) ?? false);

        var offenders = Assemblies.Api.GetTypes()
            .Where(t => t.Name.EndsWith("Controller", StringComparison.Ordinal))
            .Where(t =>
                t.GetConstructors(all).SelectMany(c => c.GetParameters()).Any(p => IsDbContext(p.ParameterType))
                || t.GetFields(all).Any(f => IsDbContext(f.FieldType))
                || t.GetProperties(all).Any(p => IsDbContext(p.PropertyType)))
            .Select(t => t.FullName ?? t.Name)
            .ToArray();

        offenders.Should().BeEmpty();
    }
}
