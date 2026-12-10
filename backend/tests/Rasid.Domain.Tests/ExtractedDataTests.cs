using Rasid.Domain.ValueObjects;

namespace Rasid.Domain.Tests;

public class ExtractedDataTests
{
    private static IEnumerable<string> Items(int count) => Enumerable.Repeat("x", count);

    [Fact]
    public void Empty_has_no_items()
    {
        ExtractedData.Empty.Claims.Should().BeEmpty();
        ExtractedData.Empty.Links.Should().BeEmpty();
        ExtractedData.Empty.Phones.Should().BeEmpty();
        ExtractedData.Empty.Entities.Should().BeEmpty();
    }

    [Fact]
    public void Null_collections_become_empty()
    {
        var data = ExtractedData.Create(null, null, null, null);

        data.Claims.Should().BeEmpty();
        data.Entities.Should().BeEmpty();
    }

    [Fact]
    public void Items_are_trimmed_and_kept_in_order()
    {
        var data = ExtractedData.Create(new[] { " a ", "b" }, new[] { " https://x.com " }, null, null);

        data.Claims.Should().Equal("a", "b");
        data.Links.Should().Equal("https://x.com");
    }

    [Fact]
    public void The_limits_are_five_five_five_and_ten()
    {
        var atLimit = ExtractedData.Create(Items(5), Items(5), Items(5), Items(10));

        atLimit.Claims.Should().HaveCount(5);
        atLimit.Links.Should().HaveCount(5);
        atLimit.Phones.Should().HaveCount(5);
        atLimit.Entities.Should().HaveCount(10);
    }

    [Fact]
    public void One_over_a_limit_is_rejected()
    {
        Action claims = () => ExtractedData.Create(Items(6), null, null, null);
        Action links = () => ExtractedData.Create(null, Items(6), null, null);
        Action phones = () => ExtractedData.Create(null, null, Items(6), null);
        Action entities = () => ExtractedData.Create(null, null, null, Items(11));

        claims.Should().Throw<ArgumentException>();
        links.Should().Throw<ArgumentException>();
        phones.Should().Throw<ArgumentException>();
        entities.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void A_blank_item_is_rejected()
    {
        Action act = () => ExtractedData.Create(new[] { "ok", "  " }, null, null, null);

        act.Should().Throw<ArgumentException>();
    }
}