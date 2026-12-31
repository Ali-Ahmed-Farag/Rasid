using System.Text.Json;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Options;
using Rasid.Infrastructure.Pii;

namespace Rasid.Contract.Tests;

/// <summary>
/// PII parity (BD-91): runs the .NET scrubber over DE's cases.json (read in place, D12) and writes results in the
/// same shape as "pii-cases --json". The CI step compares "actual" literally with the Python reference.
/// Set PII_PARITY_OUT to choose the output file; failures name case ids only, never text.
/// </summary>
public class PiiParityTests
{
    private static readonly string[] CandidateFolders =
    {
        Path.Combine("data-engineering", "contracts", "pii"),
        Path.Combine("data-platform", "contracts", "pii"),
    };

    private static string Find(string fileName)
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);

        while (dir is not null)
        {
            foreach (var folder in CandidateFolders)
            {
                var candidate = Path.Combine(dir.FullName, folder, fileName);
                if (File.Exists(candidate))
                {
                    return candidate;
                }
            }

            dir = dir.Parent;
        }

        throw new FileNotFoundException($"{fileName} was not found under any parent of the test output folder.");
    }

    [Fact]
    public void Dotnet_scrubber_matches_every_shared_case_and_writes_parity_results()
    {
        var provider = new PiiPatternsProvider(Microsoft.Extensions.Options.Options.Create(
            new PiiOptions { PatternsPath = Find("patterns.json") }));

        provider.LoadError.Should().BeNull();
        provider.PatternsVersion.Should().NotBeNull();

        var scrubber = new Scrubber(provider);

        using var document = JsonDocument.Parse(File.ReadAllText(Find("cases.json")));
        var results = new List<Dictionary<string, object>>();
        var failedIds = new List<string>();

        foreach (var item in document.RootElement.EnumerateArray())
        {
            var id = item.GetProperty("id").GetString()!;
            var input = item.GetProperty("input").GetString()!;
            var expectFailure = item.TryGetProperty("expectFailure", out var flag) && flag.GetBoolean();

            string actual;
            bool pass;
            try
            {
                actual = scrubber.Scrub(input).Text;
                pass = !expectFailure && string.Equals(actual, item.GetProperty("expected").GetString(), StringComparison.Ordinal);
            }
            catch (ScrubFailedException ex) when (expectFailure && ex.PatternId is not null)
            {
                // Same content-free string as pii-cases. Any other exception fails the test.
                actual = $"scrub_failed: {ex.PatternId}";
                pass = true;
            }

            results.Add(new Dictionary<string, object> { ["id"] = id, ["actual"] = actual, ["pass"] = pass });

            if (!pass)
            {
                failedIds.Add(id);
            }
        }

        var output = Environment.GetEnvironmentVariable("PII_PARITY_OUT");
        if (string.IsNullOrWhiteSpace(output))
        {
            output = Path.Combine(Path.GetTempPath(), "pii-dotnet-results.json");
        }

        var report = new Dictionary<string, object>
        {
            ["patternsVersion"] = provider.PatternsVersion!,
            ["total"] = results.Count,
            ["passed"] = results.Count - failedIds.Count,
            ["failed"] = failedIds.Count,
            ["results"] = results,
        };

        File.WriteAllText(output, JsonSerializer.Serialize(report));

        results.Should().NotBeEmpty();
        failedIds.Should().BeEmpty("these case ids differ from the expected output: {0}", string.Join(", ", failedIds));
    }
}
