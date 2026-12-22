namespace Rasid.Api.IntegrationTests.TestSupport;

/// <summary>Process-wide settings every test host needs before it is built.</summary>
internal static class TestHostDefaults
{
    /// <summary>
    /// Test hosts never need configuration reload. Each reloadable file source opens a FileSystemWatcher,
    /// and disposing those watchers with the host can throw NullReferenceException.
    /// </summary>
    public static void DisableConfigReload() =>
        Environment.SetEnvironmentVariable("DOTNET_hostBuilder__reloadConfigOnChange", "false");
}
