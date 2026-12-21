using System.Text.RegularExpressions;
using NetArchTest.Rules;

namespace Rasid.Architecture.Tests;

public class PiiRulesTests
{
    private static void AssertRule(TestResult result) =>
        result.IsSuccessful.Should().BeTrue(
            "failing types: {0}",
            string.Join(", ", result.FailingTypeNames ?? Array.Empty<string>()));

    private static string PiiSourceDirectory()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);

        while (dir is not null)
        {
            var candidate = Path.Combine(dir.FullName, "backend", "src", "Rasid.Infrastructure", "Pii");
            if (Directory.Exists(candidate))
            {
                return candidate;
            }

            dir = dir.Parent;
        }

        throw new DirectoryNotFoundException("Rasid.Infrastructure/Pii was not found above the test output folder.");
    }

    [Fact]
    public void Every_Regex_built_in_Infrastructure_Pii_uses_NonBacktracking()
    {
        var files = Directory.GetFiles(PiiSourceDirectory(), "*.cs");
        files.Should().NotBeEmpty();

        var constructions = new Regex(
            @"new\s+(?:System\.Text\.RegularExpressions\.)?Regex\s*\(|\bRegex\s+\w+\s*=\s*new\s*\(",
            RegexOptions.CultureInvariant);

        var staticCalls = new Regex(
            @"(?<![\w.])Regex\.(?:IsMatch|Match|Matches|Replace|Split)\s*\(|\[GeneratedRegex",
            RegexOptions.CultureInvariant);

        var offenders = new List<string>();

        foreach (var file in files)
        {
            var text = File.ReadAllText(file);

            if (staticCalls.IsMatch(text))
            {
                offenders.Add(Path.GetFileName(file) + " (static Regex call)");
            }

            foreach (Match match in constructions.Matches(text))
            {
                var end = text.IndexOf(';', match.Index);
                var statement = end < 0 ? text[match.Index..] : text[match.Index..end];

                if (!statement.Contains("NonBacktracking", StringComparison.Ordinal))
                {
                    offenders.Add(Path.GetFileName(file));
                }
            }
        }

        offenders.Should().BeEmpty();
    }

    [Fact]
    public void Application_pii_types_do_not_depend_on_regular_expressions()
    {
        var result = Types.InAssembly(Assemblies.Application)
            .That()
            .HaveNameStartingWith("Pii")
            .Or().HaveNameStartingWith("IPii")
            .Or().HaveNameMatching("Scrub")
            .Should()
            .NotHaveDependencyOn("System.Text.RegularExpressions")
            .GetResult();

        AssertRule(result);
    }

    [Fact]
    public void Infrastructure_pii_types_cannot_log()
    {
        var types = Types.InAssembly(Assemblies.Infrastructure)
            .That()
            .ResideInNamespace("Rasid.Infrastructure.Pii");

        types.GetTypes().Should().NotBeEmpty();

        AssertRule(types
            .Should()
            .NotHaveDependencyOnAny("Microsoft.Extensions.Logging", "Serilog")
            .GetResult());
    }
}