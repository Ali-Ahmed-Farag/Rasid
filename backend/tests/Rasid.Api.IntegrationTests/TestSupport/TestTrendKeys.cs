using Rasid.Application.Options;

namespace Rasid.Api.IntegrationTests.TestSupport;

/// <summary>Fake trend keys for tests, built at runtime so no literal looks like a secret.</summary>
internal static class TestTrendKeys
{
    public const string Version = "v1";

    public static readonly string Secret = new('t', TrendOptions.MinSecretLength);

    public static readonly string Json = $$"""{"{{Version}}":"{{Secret}}"}""";

    public static TrendOptions Options() => new()
    {
        HmacCurrent = Version,
        HmacKeys = new(StringComparer.Ordinal) { [Version] = Secret },
    };
}
