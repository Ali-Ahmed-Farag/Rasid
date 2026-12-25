using Microsoft.Extensions.Options;
using Rasid.Application.Interfaces;
using Rasid.Application.Options;
using Rasid.Infrastructure.Services;

namespace Rasid.Infrastructure.Tests;

public sealed class DedupKeyTests
{
    private const string V1Hash = "e18802d879f59c1a8d80d5af2c82000d6c8a1c6f90654bde63d2d63b5b457fed";
    private const string V2Hash = "ccfe133a3b7f78a3b10370fdec8375af61758adb0eda2f0f0bf9bca2bac3d187";

    private static readonly Guid ScanId = Guid.Parse("0F8FAD5B-D9CB-469F-A165-70867728950E");

    private static DedupKeyService Service(string current, params (string Version, string Secret)[] keys) =>
        new(Options.Create(new TrendOptions
        {
            HmacCurrent = current,
            HmacKeys = keys.ToDictionary(x => x.Version, x => x.Secret, StringComparer.Ordinal),
        }));

    [Fact]
    public void The_key_matches_the_fixed_test_vector()
    {
        var key = Service("v1", ("v1", "test-secret-one")).Compute(ScanId);

        key.Should().Be(new DedupKey("v1", V1Hash));
    }

    [Fact]
    public void After_rotation_the_new_key_is_stored_and_the_old_one_is_still_looked_up()
    {
        var service = Service("v2", ("v1", "test-secret-one"), ("v2", "test-secret-two"));

        service.Compute(ScanId).Should().Be(new DedupKey("v2", V2Hash));
        service.ComputeAll(ScanId).Should().Equal(new DedupKey("v2", V2Hash), new DedupKey("v1", V1Hash));
    }

    [Theory]
    [InlineData("")]
    [InlineData("v2")]
    public void A_missing_current_key_fails_without_showing_the_secrets(string current)
    {
        var service = Service(current, ("v1", "test-secret-one"));

        var compute = () => service.Compute(ScanId);
        var computeAll = () => service.ComputeAll(ScanId);

        compute.Should().Throw<InvalidOperationException>()
            .Which.Message.Should().NotContain("test-secret-one");
        computeAll.Should().Throw<InvalidOperationException>();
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
