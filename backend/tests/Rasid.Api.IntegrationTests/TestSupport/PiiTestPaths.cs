namespace Rasid.Api.IntegrationTests.TestSupport;

/// <summary>
/// Locates DE's patterns.json in place (D12): walks up from the test output folder to the repo root.
/// The folder is provisional (TD-AI-02), so both known names are tried.
/// </summary>
internal static class PiiTestPaths
{
    private static readonly string[] CandidateFolders =
    {
        Path.Combine("data-engineering", "contracts", "pii"),
        Path.Combine("data-platform", "contracts", "pii"),
    };

    public static string PatternsPath
    {
        get
        {
            var dir = new DirectoryInfo(AppContext.BaseDirectory);

            while (dir is not null)
            {
                foreach (var folder in CandidateFolders)
                {
                    var candidate = Path.Combine(dir.FullName, folder, "patterns.json");
                    if (File.Exists(candidate))
                    {
                        return candidate;
                    }
                }

                dir = dir.Parent;
            }

            throw new FileNotFoundException("patterns.json was not found under any parent of the test output folder.");
        }
    }
}