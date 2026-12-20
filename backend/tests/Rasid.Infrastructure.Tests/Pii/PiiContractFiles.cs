namespace Rasid.Infrastructure.Tests.Pii;

/// <summary>
/// Finds DE's contract files in place (D12): walks up from the test output folder to the repo root.
/// The folder is provisional (TD-AI-02), so both known names are tried.
/// </summary>
internal static class PiiContractFiles
{
    private static readonly string[] CandidateFolders =
    {
        Path.Combine("data-engineering", "contracts", "pii"),
        Path.Combine("data-platform", "contracts", "pii"),
    };

    public static string PatternsPath => Find("patterns.json");

    public static string CasesPath => Find("cases.json");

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
}