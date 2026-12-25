using Microsoft.Extensions.Options;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Infrastructure.Services;

namespace Rasid.Infrastructure.Tests;

public sealed class DedupKeyTests
{
    private const string V1Hash = "f1e910c910968173cc82914e5e2dbf89a9adf33e208642e246467c396248d49d";
    private const string V2Hash = "ea78b43eab1953ab355bbae5ec9427afae9565f926e784f64470970e4c10d89a";

    private static readonly Guid ScanId = Guid.Parse("0F8FAD5B-D9CB-469F-A165-70867728950E");

    private static readonly string FirstValue = new('a', TrendOptions.MinSecretLength);
    private static readonly string SecondValue = new('b', TrendOptions.MinSecretLength);

    private static DedupKeyService Service(string current, params (string Version, string Secret)[] keys) =>
        new(Options.Create(new TrendOptions
        {
            HmacCurrent = current,
            HmacKeys = keys.ToDictionary(x => x.Version, x => x.Secret, StringComparer.Ordinal),
        }));

    [Fact]
    public void The_key_matches_the_fixed_test_vector()
    {
        var key = Service("v1", ("v1", FirstValue)).Compute(ScanId);

        key.Should().Be(new DedupKey("v1", V1Hash));
    }

    [Fact]
    public void After_rotation_the_new_key_is_stored_and_the_old_one_is_still_looked_up()
    {
        var service = Service("v2", ("v1", FirstValue), ("v2", SecondValue));

        service.Compute(ScanId).Should().Be(new DedupKey("v2", V2Hash));
        service.ComputeAll(ScanId).Should().Equal(new DedupKey("v2", V2Hash), new DedupKey("v1", V1Hash));
    }

    [Theory]
    [InlineData("")]
    [InlineData("v2")]
    public void A_missing_current_key_fails_without_showing_the_secrets(string current)
    {
        var service = Service(current, ("v1", FirstValue));

        var compute = () => service.Compute(ScanId);
        var computeAll = () => service.ComputeAll(ScanId);

        compute.Should().Throw<InvalidOperationException>()
            .Which.Message.Should().NotContain(FirstValue);
        computeAll.Should().Throw<InvalidOperationException>();
    }

    [Theory]
    [InlineData("v1", 31)]
    [InlineData("v1", 0)]
    [InlineData("12345678901", 32)]
    public void A_weak_secret_or_a_long_version_is_refused(string version, int length)
    {
        var service = Service(version, (version, new string('a', length)));

        var act = () => service.Compute(ScanId);

        act.Should().Throw<InvalidOperationException>();
    }

    [Fact]
    public void Keys_are_read_from_json()
    {
        TrendOptions.ParseKeys("""{"v1":"a","v2":"b"}""")
            .Should().BeEquivalentTo(new Dictionary<string, string> { ["v1"] = "a", ["v2"] = "b" });
    }

    [Theory]
    [InlineData("not json")]
    [InlineData("null")]
    [InlineData("""{"v1":1}""")]
    public void Invalid_json_gives_no_keys(string json)
    {
        TrendOptions.ParseKeys(json).Should().BeEmpty();
    }
}
