using System.Text.Json;
using System.Text.Json.Nodes;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Ai;
using Rasid.Application.Services;
using Rasid.Domain.Enums;

namespace Rasid.Application.Tests;

public sealed class AiResultValidatorTests
{
    private readonly AiResultValidator _validator = new();

    private static JsonObject ValidJson() => JsonNode.Parse("""
        {
          "verdict": "Dangerous",
          "category": "Scam",
          "confidence": 0.93,
          "summary": "الرسالة دي شبه نصب. متدوسش على اللينك.",
          "reasons": ["اللينك بيقلّد اسم محفظة إلكترونية.", "الرسالة بتستعجلك."],
          "sources": [
            { "type": "ThreatFeed", "title": "قائمة تصيّد", "url": "https://example.org/feed" },
            { "type": "ModelAnalysis", "title": "تحليل النظام", "url": null }
          ],
          "extracted": { "claims": ["ربحت جايزة"], "links": ["http://fake-wallet.example/win"], "phones": [], "entities": [] },
          "agents": { "messageAnalyzer": "Succeeded", "linkChecker": "Succeeded", "factResearcher": "Succeeded", "verdictWriter": "Succeeded" },
          "ocrText": null
        }
        """)!.AsObject();

    private static AiAnalysisResult Parse(JsonObject json) =>
        JsonSerializer.Deserialize<AiAnalysisResult>(json.ToJsonString(), AiJson.Options)!;

    private AiCallException Fails(Action<JsonObject> mutate, InputType inputType = InputType.Text)
    {
        var json = ValidJson();
        mutate(json);

        var act = () => _validator.Validate(Parse(json), inputType);

        var exception = act.Should().Throw<AiCallException>().Which;
        exception.Code.Should().Be(ErrorCodes.InternalError);
        exception.Retryable.Should().BeFalse();

        return exception;
    }

    [Fact]
    public void Valid_plain_text_result_passes_and_is_stored_as_arabic()
    {
        var result = _validator.Validate(Parse(ValidJson()), InputType.Text);

        result.Verdict.Should().Be(Verdict.Dangerous);
        result.Category.Should().Be(Category.Scam);
        result.Confidence.Should().Be(0.93m);
        result.Summary.Languages.Should().Equal("ar");
        result.Reasons.Should().HaveCount(2);
        result.Sources.Should().HaveCount(2);
        result.Extracted.Claims.Should().Equal("ربحت جايزة");
        result.Agents.IsFinal.Should().BeTrue();
        result.OcrText.Should().BeNull();
    }

    [Fact]
    public void Valid_bilingual_result_passes()
    {
        var json = ValidJson();
        json["summary"] = new JsonObject { ["ar"] = "ملخص", ["en"] = "Summary" };
        json["reasons"] = new JsonArray(
            new JsonObject { ["ar"] = "سبب", ["en"] = "Reason" },
            new JsonObject { ["ar"] = "سبب تاني", ["en"] = "Another reason" });

        var result = _validator.Validate(Parse(json), InputType.Text);

        result.Summary.IsBilingual.Should().BeTrue();
        result.Reasons.Should().OnlyContain(reason => reason.IsBilingual);
    }

    [Fact]
    public void Single_language_map_passes()
    {
        var json = ValidJson();
        json["summary"] = new JsonObject { ["en"] = "Summary" };
        json["reasons"] = new JsonArray(new JsonObject { ["en"] = "Reason" });

        var result = _validator.Validate(Parse(json), InputType.Text);

        result.Summary.Languages.Should().Equal("en");
    }

    [Fact]
    public void Empty_ocr_unsure_result_passes()
    {
        var json = ValidJson();
        json["verdict"] = "Unsure";
        json["category"] = null;
        json["confidence"] = 0;
        json["summary"] = "مفيش نص واضح في الصورة.";
        json["reasons"] = new JsonArray();
        json["sources"] = new JsonArray();
        json["extracted"] = JsonNode.Parse("""{ "claims": [], "links": [], "phones": [], "entities": [] }""");
        json["agents"] = JsonNode.Parse("""{ "messageAnalyzer": "Skipped", "linkChecker": "Skipped", "factResearcher": "Skipped", "verdictWriter": "Skipped" }""");
        json["ocrText"] = string.Empty;

        var result = _validator.Validate(Parse(json), InputType.Image);

        result.Verdict.Should().Be(Verdict.Unsure);
        result.Category.Should().BeNull();
        result.Confidence.Should().Be(0m);
    }

    [Fact]
    public void Failed_agent_with_valid_result_passes()
    {
        var json = ValidJson();
        json["agents"]!["factResearcher"] = "Failed";

        var result = _validator.Validate(Parse(json), InputType.Text);

        result.Agents.FactResearcher.Should().Be(AgentStatus.Failed);
    }

    [Fact]
    public void Null_result_fails()
    {
        var act = () => _validator.Validate(null, InputType.Text);

        act.Should().Throw<AiCallException>().Which.Code.Should().Be(ErrorCodes.InternalError);
    }

    [Theory]
    [InlineData("Bogus")]
    [InlineData("dangerous")]
    [InlineData("1")]
    [InlineData("Safe,Dangerous")]
    [InlineData("")]
    public void Invalid_verdict_fails(string verdict) => Fails(json => json["verdict"] = verdict);

    [Fact]
    public void Missing_verdict_fails() => Fails(json => json.Remove("verdict"));

    [Fact]
    public void Invalid_category_fails() => Fails(json => json["category"] = "Phishing");

    [Theory]
    [InlineData("Safe")]
    [InlineData("Suspicious")]
    [InlineData("Dangerous")]
    public void Null_category_with_non_unsure_verdict_fails(string verdict) =>
        Fails(json =>
        {
            json["verdict"] = verdict;
            json["category"] = null;
        });

    [Fact]
    public void Null_category_with_unsure_verdict_passes()
    {
        var json = ValidJson();
        json["verdict"] = "Unsure";
        json["category"] = null;

        var result = _validator.Validate(Parse(json), InputType.Text);

        result.Category.Should().BeNull();
    }

    [Theory]
    [InlineData(-0.01)]
    [InlineData(1.01)]
    public void Confidence_out_of_range_fails(double confidence) => Fails(json => json["confidence"] = confidence);

    [Fact]
    public void Missing_confidence_fails() => Fails(json => json.Remove("confidence"));

    [Theory]
    [InlineData(0)]
    [InlineData(1)]
    public void Confidence_boundaries_pass(int confidence)
    {
        var json = ValidJson();
        json["confidence"] = confidence;

        var act = () => _validator.Validate(Parse(json), InputType.Text);

        act.Should().NotThrow();
    }

    [Theory]
    [InlineData("Pending")]
    [InlineData("Running")]
    [InlineData("Weird")]
    public void Non_final_or_unknown_agent_status_fails(string status) =>
        Fails(json => json["agents"]!["linkChecker"] = status);

    [Fact]
    public void Missing_agents_fails() => Fails(json => json.Remove("agents"));

    [Fact]
    public void Summary_over_280_characters_fails() => Fails(json => json["summary"] = new string('ع', 281));

    [Fact]
    public void Summary_at_280_characters_passes()
    {
        var json = ValidJson();
        json["summary"] = new string('ع', 280);

        var act = () => _validator.Validate(Parse(json), InputType.Text);

        act.Should().NotThrow();
    }

    [Fact]
    public void Summary_limit_applies_per_language()
    {
        var json = ValidJson();
        json["summary"] = new JsonObject { ["ar"] = "ملخص", ["en"] = new string('a', 281) };
        json["reasons"] = new JsonArray();

        var act = () => _validator.Validate(Parse(json), InputType.Text);

        act.Should().Throw<AiCallException>();
    }

    [Fact]
    public void Missing_summary_fails() => Fails(json => json.Remove("summary"));

    [Fact]
    public void Empty_summary_fails() => Fails(json => json["summary"] = "   ");

    [Fact]
    public void Unsupported_language_key_fails() =>
        Fails(json =>
        {
            json["summary"] = new JsonObject { ["fr"] = "Résumé" };
            json["reasons"] = new JsonArray();
        });

    [Fact]
    public void Language_key_en_us_fails() =>
        Fails(json =>
        {
            json["summary"] = new JsonObject { ["en-US"] = "Summary" };
            json["reasons"] = new JsonArray();
        });

    [Fact]
    public void More_than_five_reasons_fails() =>
        Fails(json => json["reasons"] = new JsonArray("a", "b", "c", "d", "e", "f"));

    [Fact]
    public void Reason_over_160_characters_fails() =>
        Fails(json => json["reasons"] = new JsonArray(new string('ع', 161)));

    [Fact]
    public void Missing_reasons_fails() => Fails(json => json.Remove("reasons"));

    [Fact]
    public void Reasons_with_different_languages_than_summary_fails() =>
        Fails(json =>
        {
            json["summary"] = new JsonObject { ["ar"] = "ملخص", ["en"] = "Summary" };
            json["reasons"] = new JsonArray(new JsonObject { ["ar"] = "سبب" });
        });

    [Fact]
    public void Mixed_shapes_plain_summary_with_map_reasons_fails() =>
        Fails(json => json["reasons"] = new JsonArray(new JsonObject { ["ar"] = "سبب" }));

    [Fact]
    public void Mixed_shapes_map_summary_with_plain_reasons_fails() =>
        Fails(json => json["summary"] = new JsonObject { ["ar"] = "ملخص" });

    [Fact]
    public void Threat_feed_without_url_fails() =>
        Fails(json => json["sources"]![0]!["url"] = null);

    [Theory]
    [InlineData("/relative/path")]
    [InlineData("ftp://example.org/file")]
    [InlineData("not a url")]
    [InlineData("")]
    public void Invalid_source_url_fails(string url) =>
        Fails(json => json["sources"]![0]!["url"] = url);

    [Fact]
    public void Model_analysis_with_url_fails() =>
        Fails(json => json["sources"]![1]!["url"] = "https://example.org");

    [Fact]
    public void User_reports_with_url_fails() =>
        Fails(json => json["sources"] = new JsonArray(
            new JsonObject { ["type"] = "UserReports", ["title"] = "بلاغات", ["url"] = "https://example.org" }));

    [Theory]
    [InlineData("FactCheck")]
    [InlineData("KnowledgeBase")]
    public void Fact_check_and_knowledge_base_allow_null_url(string type)
    {
        var json = ValidJson();
        json["sources"] = new JsonArray(new JsonObject { ["type"] = type, ["title"] = "مصدر", ["url"] = null });

        var result = _validator.Validate(Parse(json), InputType.Text);

        result.Sources.Should().ContainSingle().Which.Url.Should().BeNull();
    }

    [Fact]
    public void Fact_check_with_relative_url_fails() =>
        Fails(json => json["sources"] = new JsonArray(
            new JsonObject { ["type"] = "FactCheck", ["title"] = "مصدر", ["url"] = "relative" }));

    [Fact]
    public void Invalid_source_type_fails() => Fails(json => json["sources"]![0]!["type"] = "Wikipedia");

    [Fact]
    public void Source_title_over_300_characters_fails() =>
        Fails(json => json["sources"]![0]!["title"] = new string('ع', 301));

    [Fact]
    public void Empty_source_title_fails() => Fails(json => json["sources"]![0]!["title"] = " ");

    [Fact]
    public void More_than_eight_sources_fails() =>
        Fails(json =>
        {
            var sources = new JsonArray();

            for (var i = 0; i < 9; i++)
            {
                sources.Add(new JsonObject { ["type"] = "ModelAnalysis", ["title"] = $"تحليل {i}", ["url"] = null });
            }

            json["sources"] = sources;
        });

    [Fact]
    public void Missing_sources_fails() => Fails(json => json.Remove("sources"));

    [Fact]
    public void More_than_five_claims_fails() =>
        Fails(json => json["extracted"]!["claims"] = new JsonArray("1", "2", "3", "4", "5", "6"));

    [Fact]
    public void More_than_ten_entities_fails() =>
        Fails(json =>
        {
            var entities = new JsonArray();

            for (var i = 0; i < 11; i++)
            {
                entities.Add($"entity-{i}");
            }

            json["extracted"]!["entities"] = entities;
        });

    [Fact]
    public void Invalid_extracted_link_fails() =>
        Fails(json => json["extracted"]!["links"] = new JsonArray("not-a-url"));

    [Fact]
    public void Blank_extracted_item_fails() =>
        Fails(json => json["extracted"]!["claims"] = new JsonArray("  "));

    [Fact]
    public void Missing_extracted_fails() => Fails(json => json.Remove("extracted"));

    [Theory]
    [InlineData(InputType.Text)]
    [InlineData(InputType.Link)]
    public void Ocr_text_on_text_or_link_fails(InputType inputType) =>
        Fails(json => json["ocrText"] = "some text", inputType);

    [Fact]
    public void Ocr_text_on_image_passes()
    {
        var json = ValidJson();
        json["ocrText"] = "نص مستخرج";

        var result = _validator.Validate(Parse(json), InputType.Image);

        result.OcrText.Should().Be("نص مستخرج");
    }

    [Fact]
    public void Ocr_text_at_20000_characters_passes()
    {
        var json = ValidJson();
        json["ocrText"] = new string('ع', 20_000);

        var result = _validator.Validate(Parse(json), InputType.Image);

        result.OcrText.Should().HaveLength(20_000);
    }

    [Fact]
    public void Ocr_text_over_20000_characters_fails() =>
        Fails(json => json["ocrText"] = new string('ع', 20_001), InputType.Image);

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void Null_or_missing_ocr_text_on_image_passes(bool remove)
    {
        var json = ValidJson();

        if (remove)
        {
            json.Remove("ocrText");
        }

        var result = _validator.Validate(Parse(json), InputType.Image);

        result.OcrText.Should().BeNull();
    }

    [Fact]
    public void Error_message_never_contains_response_content()
    {
        const string secret = "SECRET-CONTENT-123";

        var exception = Fails(json => json["verdict"] = secret);

        exception.Message.Should().NotContain(secret);
    }
}
