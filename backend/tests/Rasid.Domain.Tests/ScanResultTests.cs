using Rasid.Domain.Entities;
using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;

namespace Rasid.Domain.Tests;

public class ScanResultTests
{
    private static readonly Guid ScanId = Guid.NewGuid();
    private static readonly AgentStatuses Succeeded = AgentStatuses.All(AgentStatus.Succeeded);
    private static readonly string Emoji = char.ConvertFromUtf32(0x1F600);

    private static LocalizedText Ar(string text) => LocalizedText.Single("ar", text);

    private static ScanResult Make(
        Verdict verdict = Verdict.Dangerous,
        Category? category = Category.Scam,
        decimal confidence = 0.93m,
        LocalizedText? summary = null,
        IEnumerable<LocalizedText>? reasons = null,
        AgentStatuses? agents = null,
        string? ocrText = null,
        Guid? scanId = null)
    {
        return ScanResult.Create(
            scanId ?? ScanId,
            verdict,
            category,
            confidence,
            summary ?? LocalizedText.Bilingual("ملخص", "summary"),
            reasons ?? new[] { LocalizedText.Bilingual("سبب", "reason") },
            null,
            agents ?? Succeeded,
            ocrText);
    }

    // ---------- الإنشاء ----------

    [Fact]
    public void Create_keeps_every_field()
    {
        var extracted = ExtractedData.Create(new[] { "ربحت جايزة" }, new[] { "http://fake.example/win" }, null, null);
        var summary = LocalizedText.Bilingual("ملخص", "summary");
        var reasons = new[] { LocalizedText.Bilingual("سبب 1", "reason 1"), LocalizedText.Bilingual("سبب 2", "reason 2") };

        var result = ScanResult.Create(ScanId, Verdict.Dangerous, Category.Scam, 0.93m, summary, reasons, extracted, Succeeded, "ocr");

        result.ScanId.Should().Be(ScanId);
        result.Verdict.Should().Be(Verdict.Dangerous);
        result.Category.Should().Be(Category.Scam);
        result.Confidence.Should().Be(0.93m);
        result.Summary.Should().Be(summary);
        result.Reasons.Should().Equal(reasons);
        result.Extracted.Should().BeSameAs(extracted);
        result.Agents.Should().Be(Succeeded);
        result.OcrText.Should().Be("ocr");
    }

    [Fact]
    public void Extracted_defaults_to_empty_when_not_given()
    {
        Make().Extracted.Should().BeSameAs(ExtractedData.Empty);
    }

    [Fact]
    public void Create_rejects_an_empty_scan_id()
    {
        Action act = () => Make(scanId: Guid.Empty);

        act.Should().Throw<ArgumentException>();
    }

    // ---------- الفئة والثقة ----------

    [Theory]
    [InlineData(Verdict.Safe)]
    [InlineData(Verdict.Suspicious)]
    [InlineData(Verdict.Dangerous)]
    public void Category_is_required_unless_the_verdict_is_unsure(Verdict verdict)
    {
        Action act = () => Make(verdict: verdict, category: null);

        act.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void Unsure_without_a_category_is_the_empty_ocr_result()
    {
        var result = Make(
            verdict: Verdict.Unsure,
            category: null,
            confidence: 0m,
            agents: AgentStatuses.AllSkipped,
            ocrText: string.Empty);

        result.Category.Should().BeNull();
        result.Confidence.Should().Be(0m);
        result.OcrText.Should().BeEmpty();
    }

    [Fact]
    public void Unsure_may_still_carry_a_category()
    {
        Make(verdict: Verdict.Unsure, category: Category.Normal).Category.Should().Be(Category.Normal);
    }

    [Theory]
    [InlineData(0.0)]
    [InlineData(0.5)]
    [InlineData(1.0)]
    public void Confidence_accepts_zero_to_one(double value)
    {
        Make(confidence: (decimal)value).Confidence.Should().Be((decimal)value);
    }

    [Theory]
    [InlineData(-0.01)]
    [InlineData(1.01)]
    public void Confidence_outside_zero_to_one_is_rejected(double value)
    {
        Action act = () => Make(confidence: (decimal)value);

        act.Should().Throw<ArgumentOutOfRangeException>();
    }

    // ---------- الوكلاء ----------

    [Theory]
    [InlineData(AgentStatus.Pending)]
    [InlineData(AgentStatus.Running)]
    public void A_stored_result_needs_final_agent_statuses(AgentStatus status)
    {
        Action act = () => Make(agents: AgentStatuses.All(status));

        act.Should().Throw<ArgumentException>();
    }

    // ---------- الملخص ----------

    [Fact]
    public void Summary_accepts_exactly_280_characters()
    {
        var result = Make(summary: Ar(new string('ص', 280)), reasons: Array.Empty<LocalizedText>());

        result.Summary.LongestLength().Should().Be(280);
    }

    [Fact]
    public void Summary_with_281_characters_is_rejected()
    {
        Action act = () => Make(summary: Ar(new string('ص', 281)), reasons: Array.Empty<LocalizedText>());

        act.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void Summary_length_is_per_language_and_counts_code_points()
    {
        var emoji280 = string.Concat(Enumerable.Repeat(Emoji, 280));

        var fine = Make(summary: Ar(emoji280), reasons: Array.Empty<LocalizedText>());
        Action tooLongEnglish = () => Make(
            summary: LocalizedText.Bilingual("ا", new string('a', 281)),
            reasons: Array.Empty<LocalizedText>());

        fine.Summary.LongestLength().Should().Be(280);
        tooLongEnglish.Should().Throw<ArgumentException>();
    }

    // ---------- الأسباب ----------

    [Fact]
    public void Up_to_five_reasons_are_accepted()
    {
        var reasons = Enumerable.Range(0, 5).Select(_ => Ar("سبب"));

        Make(summary: Ar("ملخص"), reasons: reasons).Reasons.Should().HaveCount(5);
    }

    [Fact]
    public void Six_reasons_are_rejected()
    {
        var reasons = Enumerable.Range(0, 6).Select(_ => Ar("سبب"));

        Action act = () => Make(summary: Ar("ملخص"), reasons: reasons);

        act.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void A_reason_is_at_most_160_characters()
    {
        var fine = Make(summary: Ar("ملخص"), reasons: new[] { Ar(new string('س', 160)) });
        Action tooLong = () => Make(summary: Ar("ملخص"), reasons: new[] { Ar(new string('س', 161)) });

        fine.Reasons.Should().HaveCount(1);
        tooLong.Should().Throw<ArgumentException>();
    }

    // ---------- اتساق اللغات ----------

    [Fact]
    public void A_fully_single_language_result_is_accepted()
    {
        var result = Make(
            summary: LocalizedText.Single("en", "summary"),
            reasons: new[] { LocalizedText.Single("en", "reason") });

        result.Summary.Languages.Should().Equal("en");
        result.Reasons[0].Languages.Should().Equal("en");
    }

    [Fact]
    public void A_reason_with_other_languages_than_the_summary_is_rejected()
    {
        Action bilingualSummarySingleReason = () => Make(
            summary: LocalizedText.Bilingual("ا", "a"),
            reasons: new[] { Ar("سبب") });

        Action singleSummaryBilingualReason = () => Make(
            summary: Ar("ملخص"),
            reasons: new[] { LocalizedText.Bilingual("س", "r") });

        Action differentSingleLanguages = () => Make(
            summary: Ar("ملخص"),
            reasons: new[] { LocalizedText.Single("en", "reason") });

        bilingualSummarySingleReason.Should().Throw<ArgumentException>();
        singleSummaryBilingualReason.Should().Throw<ArgumentException>();
        differentSingleLanguages.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void Summary_resolves_by_the_requested_language()
    {
        var result = Make(summary: LocalizedText.Bilingual("ملخص", "summary"));

        result.Summary.Resolve("en").Should().Be("summary");
        result.Summary.Resolve("ar").Should().Be("ملخص");
    }

    // ---------- الـ OCR ----------

    [Fact]
    public void Ocr_text_is_kept_as_is_up_to_20000_characters()
    {
        Make(ocrText: null).OcrText.Should().BeNull();
        Make(ocrText: new string('x', 20_000)).OcrText!.Length.Should().Be(20_000);
    }

    [Fact]
    public void Longer_ocr_text_is_truncated_to_20000_code_points()
    {
        Make(ocrText: new string('x', 25_000)).OcrText!.Length.Should().Be(20_000);
    }

    [Fact]
    public void Truncation_never_splits_a_character()
    {
        var emojis = string.Concat(Enumerable.Repeat(Emoji, 20_001));

        var stored = Make(ocrText: emojis).OcrText!;

        LocalizedText.CountCodePoints(stored).Should().Be(20_000);
        stored.Length.Should().Be(40_000);
    }
}