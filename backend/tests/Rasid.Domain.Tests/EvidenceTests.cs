using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Tests;

public class EvidenceTests
{
    private static readonly Guid ScanId = Guid.NewGuid();

    private static Evidence Make(SourceType type, string? url, string title = "عنوان", int ordinal = 0) =>
        Evidence.Create(ScanId, type, title, url, ordinal);

    [Fact]
    public void Create_keeps_every_field()
    {
        var evidence = Make(SourceType.ThreatFeed, "https://example.org/feed", "قائمة تصيّد", 3);

        evidence.ScanId.Should().Be(ScanId);
        evidence.Type.Should().Be(SourceType.ThreatFeed);
        evidence.Title.Should().Be("قائمة تصيّد");
        evidence.Url.Should().Be("https://example.org/feed");
        evidence.Ordinal.Should().Be(3);
        evidence.Id.Should().NotBe(Guid.Empty);
    }

    // ---------- قواعد الرابط حسب النوع (BD-33) ----------

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("   ")]
    public void A_threat_feed_needs_a_url(string? url)
    {
        Action act = () => Make(SourceType.ThreatFeed, url);

        act.Should().Throw<ArgumentException>();
    }

    [Theory]
    [InlineData(SourceType.ModelAnalysis)]
    [InlineData(SourceType.UserReports)]
    public void Model_analysis_and_user_reports_have_no_url(SourceType type)
    {
        Make(type, null).Url.Should().BeNull();

        Action act = () => Make(type, "https://example.org");

        act.Should().Throw<ArgumentException>();
    }

    [Theory]
    [InlineData(SourceType.FactCheck)]
    [InlineData(SourceType.KnowledgeBase)]
    public void Fact_check_and_knowledge_base_may_or_may_not_have_a_url(SourceType type)
    {
        Make(type, null).Url.Should().BeNull();
        Make(type, "http://example.org/x").Url.Should().Be("http://example.org/x");
    }

    [Theory]
    [InlineData("ftp://example.org")]
    [InlineData("javascript:alert(1)")]
    [InlineData("mailto:a@b.com")]
    [InlineData("/relative/path")]
    [InlineData("example.org")]
    public void A_url_must_be_absolute_http_or_https(string url)
    {
        Action act = () => Make(SourceType.FactCheck, url);

        act.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void A_url_is_at_most_2048_characters()
    {
        var prefix = "https://a.com/";
        var exactly = prefix + new string('x', 2048 - prefix.Length);
        var tooLong = exactly + "x";

        Make(SourceType.FactCheck, exactly).Url!.Length.Should().Be(2048);

        Action act = () => Make(SourceType.FactCheck, tooLong);

        act.Should().Throw<ArgumentException>();
    }

    // ---------- العنوان والترتيب ----------

    [Fact]
    public void Title_is_trimmed_and_required()
    {
        Make(SourceType.KnowledgeBase, null, "  t  ").Title.Should().Be("t");

        Action blank = () => Make(SourceType.KnowledgeBase, null, "   ");

        blank.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void Title_is_at_most_300_characters()
    {
        Make(SourceType.KnowledgeBase, null, new string('a', 300)).Title.Length.Should().Be(300);

        Action act = () => Make(SourceType.KnowledgeBase, null, new string('a', 301));

        act.Should().Throw<ArgumentException>();
    }

    [Theory]
    [InlineData(0)]
    [InlineData(7)]
    public void Ordinal_accepts_zero_to_seven(int ordinal)
    {
        Make(SourceType.KnowledgeBase, null, ordinal: ordinal).Ordinal.Should().Be(ordinal);
    }

    [Theory]
    [InlineData(-1)]
    [InlineData(8)]
    public void Ordinal_outside_zero_to_seven_is_rejected(int ordinal)
    {
        Action act = () => Make(SourceType.KnowledgeBase, null, ordinal: ordinal);

        act.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void An_empty_scan_id_is_rejected()
    {
        Action act = () => Evidence.Create(Guid.Empty, SourceType.KnowledgeBase, "t", null, 0);

        act.Should().Throw<ArgumentException>();
    }
}