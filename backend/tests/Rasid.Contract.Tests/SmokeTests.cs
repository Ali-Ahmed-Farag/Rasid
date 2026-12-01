using System.Reflection;

namespace Rasid.Contract.Tests;

public class SmokeTests
{
    [Fact]
    public void Contract_test_project_can_see_application_contracts()
    {
        var assembly = Assembly.Load("Rasid.Application");

        assembly.Should().NotBeNull();
    }
}