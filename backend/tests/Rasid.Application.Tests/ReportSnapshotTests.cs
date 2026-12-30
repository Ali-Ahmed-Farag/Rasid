using System.Globalization;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.Interfaces;
using Rasid.Application.Services;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;

namespace Rasid.Application.Tests;

public class ReportSnapshotTests
{
    private const string Secret = "01012345678";

    private sealed class FakeScrubber : IScrubber
    {
        public ScrubResult Scrub(string text) => new(text.Replace(Secret, "[PHONE]"), "test");
    }

    private sealed class FailingScrubber : IScrubber
    {
        public ScrubResult Scrub(string text) => throw new ScrubFailedException();
    }

    private static ScanResult Result(params string[] links) => ScanResult.Create(
        Guid.NewGuid(),
        Verdict.Dangerous,
        Category.Scam,
        0.93m,
        LocalizedText.Bilingual($"ملخص {Secret}", $"summary {Secret}"),
        [LocalizedText.Bilingual($"سبب {Secret}", $"reason {Secret}")],
        ExtractedData.Create([$"claim {Secret}"], links, [Secret], ["entity-name"]),
        AgentStatuses.All(AgentStatus.Succeeded),
        "ocr-text");

    private static Evidence Source(string title, int ordinal) =>
        Evidence.Create(Guid.NewGuid(), SourceType.FactCheck, title, "https://example.com/a", ordinal);

    [Fact]
    public void A_direct_text_report_has_no_snapshot()
    {
        ReportSnapshot.Build(null, [], new FakeScrubber()).Should().BeNull();
    }

    [Fact]
    public void Only_allow_listed_data_is_stored_and_texts_are_scrubbed_in_every_language()
    {
        var snapshot = ReportSnapshot.Build(Result(), [Source("second", 1), Source("first", 0)], new FakeScrubber())!;
        var json = snapshot.ToJson();

        json.Should().NotContain(Secret).And.NotContain("entity-name").And.NotContain("ocr-text");
        json.Should().NotContain("phones").And.NotContain("entities");
        snapshot.Summary["ar"].Should().Be("ملخص [PHONE]");
        snapshot.Summary["en"].Should().Be("summary [PHONE]");
        snapshot.Claims.Should().Equal("claim [PHONE]");
        snapshot.Sources.Select(s => s.Title).Should().Equal("first", "second");
    }

    [Fact]
    public void Links_are_reduced_to_distinct_lower_case_punycode_hosts()
    {
        var result = Result(
            "https://Fake-Wallet.example/login?phone=" + Secret,
            "http://fake-wallet.example/other",
            "https://bücher.example/x",
            "not a link",
            "mailto:someone@mail.example");

        var snapshot = ReportSnapshot.Build(result, [], new FakeScrubber())!;

        snapshot.Links.Should().Equal("fake-wallet.example", "xn--bcher-kva.example");
    }

    [Fact]
    public void It_survives_json_and_resolves_to_the_requested_language()
    {
        var stored = ReportSnapshot.Build(Result(), [Source("title", 0)], new FakeScrubber())!.ToJson();

        var english = ReportSnapshot.FromJson(stored).ToDto("en");
        var arabic = ReportSnapshot.FromJson(stored).ToDto("ar");

        english.Summary.Should().Be("summary [PHONE]");
        arabic.Summary.Should().Be("ملخص [PHONE]");
        english.Reasons.Should().Equal("reason [PHONE]");
        english.Verdict.Should().Be(Verdict.Dangerous);
        english.Confidence.Should().Be(0.93m);
        english.Agents.VerdictWriter.Should().Be(AgentStatus.Succeeded);
    }

    [Theory]
    [InlineData("ar", "تحليل النظام", "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها")]
    [InlineData("en", "System analysis", "Reviewed anonymized user reports")]
    public void System_source_titles_follow_the_request_language(string language, string model, string reports)
    {
        var evidence = new[]
        {
            Evidence.Create(Guid.NewGuid(), SourceType.ModelAnalysis, "stored model", null, 0),
            Evidence.Create(Guid.NewGuid(), SourceType.UserReports, "stored reports", null, 1),
            Source("kept", 2),
        };
        var snapshot = ReportSnapshot.Build(Result(), evidence, new FakeScrubber())!;
        var original = CultureInfo.CurrentUICulture;

        try
        {
            CultureInfo.CurrentUICulture = new CultureInfo(language);

            snapshot.ToDto(language).Sources.Select(s => s.Title).Should().Equal(model, reports, "kept");
        }
        finally
        {
            CultureInfo.CurrentUICulture = original;
        }
    }

    [Fact]
    public void A_scrub_failure_propagates()
    {
        var act = () => ReportSnapshot.Build(Result(), [], new FailingScrubber());

        act.Should().Throw<ScrubFailedException>();
    }
}
