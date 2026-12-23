using System.Globalization;
using Rasid.Application.DTOs.Internal;
using Rasid.Application.DTOs.Reports;
using Rasid.Application.DTOs.Users;
using Rasid.Application.Validators;
using Rasid.Domain.Enums;

namespace Rasid.Application.Tests;

public class ReportValidatorsTests
{
    private static readonly CreateReportRequestValidator Create = new();
    private static readonly ReviewReportRequestValidator Review = new();
    private static readonly ReportOutcomeRequestValidator Outcome = new();
    private static readonly string Emoji = char.ConvertFromUtf32(0x1F600);

    private static string[] Fields(FluentValidation.Results.ValidationResult result) =>
        result.Errors.Select(e => e.PropertyName).Distinct().ToArray();

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("   ")]
    public void A_scan_report_with_a_blank_text_is_valid(string? text)
    {
        Create.Validate(new CreateReportRequest(Guid.NewGuid(), text, true)).IsValid.Should().BeTrue();
    }

    [Fact]
    public void Exactly_one_of_scan_and_text_is_required()
    {
        Fields(Create.Validate(new CreateReportRequest(Guid.NewGuid(), "a long enough text", true))).Should().Equal("Text");
        Fields(Create.Validate(new CreateReportRequest(null, null, true))).Should().Equal("Text");
        Fields(Create.Validate(new CreateReportRequest(Guid.Empty, null, true))).Should().Equal("ScanId");
    }

    [Fact]
    public void Consent_is_required()
    {
        Fields(Create.Validate(new CreateReportRequest(Guid.NewGuid(), null, false))).Should().Equal("ConsentGiven");
    }

    [Theory]
    [InlineData(9, false)]
    [InlineData(10, true)]
    [InlineData(4000, true)]
    [InlineData(4001, false)]
    public void Direct_text_is_10_to_4000_code_points_after_trimming(int length, bool valid)
    {
        var text = "  " + string.Concat(Enumerable.Repeat(Emoji, length)) + "  ";

        Create.Validate(new CreateReportRequest(null, text, true)).IsValid.Should().Be(valid);
    }

    [Fact]
    public void Review_needs_a_known_decision()
    {
        Fields(Review.Validate(new ReviewReportRequest(null, null, null))).Should().Equal("Decision");
        Fields(Review.Validate(new ReviewReportRequest((ReviewAction)9, null, null))).Should().Equal("Decision");
    }

    [Fact]
    public void Accept_checks_the_category_and_the_note_length()
    {
        var atLimit = new ReviewReportRequest(ReviewAction.Accept, Category.Scam, new string('a', 500));
        var tooLong = atLimit with { Note = new string('a', 501) };
        var unknown = atLimit with { Category = (Category)9 };

        Review.Validate(atLimit).IsValid.Should().BeTrue();
        Fields(Review.Validate(tooLong)).Should().Equal("Note");
        Fields(Review.Validate(unknown)).Should().Equal("Category");
    }

    [Fact]
    public void Reject_ignores_the_category_and_the_note()
    {
        var request = new ReviewReportRequest(ReviewAction.Reject, (Category)9, new string('a', 501));

        Review.Validate(request).IsValid.Should().BeTrue();
    }

    [Theory]
    [InlineData(ReportOutcome.Ingested, "v1.2_3-a", true)]
    [InlineData(ReportOutcome.Ingested, null, false)]
    [InlineData(ReportOutcome.Ingested, "", false)]
    [InlineData(ReportOutcome.Ingested, "v1\n", false)]
    [InlineData(ReportOutcome.Ingested, "v 1", false)]
    [InlineData(ReportOutcome.Discarded, null, true)]
    [InlineData(ReportOutcome.Discarded, "bad version", false)]
    public void Outcome_checks_the_dataset_version(ReportOutcome outcome, string? version, bool valid)
    {
        Outcome.Validate(new ReportOutcomeRequest(outcome, version)).IsValid.Should().Be(valid);
    }

    [Fact]
    public void Dataset_version_is_at_most_64_characters()
    {
        Outcome.Validate(new ReportOutcomeRequest(ReportOutcome.Ingested, new string('v', 64))).IsValid.Should().BeTrue();
        Outcome.Validate(new ReportOutcomeRequest(ReportOutcome.Ingested, new string('v', 65))).IsValid.Should().BeFalse();
    }

    [Fact]
    public void Outcome_is_required()
    {
        Fields(Outcome.Validate(new ReportOutcomeRequest(null, null))).Should().Equal("Outcome");
    }

    [Fact]
    public void Deleting_data_needs_a_confirmation()
    {
        var validator = new DeleteMyDataRequestValidator();

        validator.Validate(new DeleteMyDataRequest(true)).IsValid.Should().BeTrue();
        validator.Validate(new DeleteMyDataRequest(false)).IsValid.Should().BeFalse();
    }

    [Fact]
    public void Messages_are_available_in_both_languages()
    {
        var original = CultureInfo.CurrentUICulture;
        var request = new CreateReportRequest(null, "short", true);

        try
        {
            CultureInfo.CurrentUICulture = new CultureInfo("ar");
            var arabic = Create.Validate(request).Errors.Single().ErrorMessage;

            CultureInfo.CurrentUICulture = new CultureInfo("en");
            var english = Create.Validate(request).Errors.Single().ErrorMessage;

            english.Should().Be("Report text must be between 10 and 4000 characters.");
            arabic.Should().NotBe(english).And.Contain("4000");
        }
        finally
        {
            CultureInfo.CurrentUICulture = original;
        }
    }
}
