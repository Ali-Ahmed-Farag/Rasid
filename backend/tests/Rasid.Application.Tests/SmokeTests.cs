using System.Reflection;

namespace Rasid.Application.Tests;

public class SmokeTests
{
    [Fact]
    public void Application_assembly_loads()
    {
        var assembly = Assembly.Load("Rasid.Application");

        assembly.GetName().Name.Should().Be("Rasid.Application");
    }
}