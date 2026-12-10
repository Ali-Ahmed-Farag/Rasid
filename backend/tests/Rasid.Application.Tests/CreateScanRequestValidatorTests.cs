using System.Globalization;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Scans;
using Rasid.Application.Validators;
using Rasid.Domain.Enums;

namespace Rasid.Application.Tests;

public class CreateScanRequestValidatorTests
{
    private static readonly CreateScanRequestValidator Validator = new();
    private static readonly string Emoji = char.ConvertFromUtf32(0x1F600);

    private static T InCulture<T>(string culture, Func<T> action)
    {
        var original = CultureInfo.CurrentUICulture;

        try
        {
            CultureInfo.CurrentUICulture = new CultureInfo(culture);
            return action();
        }
        finally
        {
            CultureInfo.CurrentUICulture = original;
        }
    }

    [Fact]
    public void Text_up_to_4000_code_points_is_valid()
    {
        var exact = new CreateScanRequest(InputType.Text, new string('a', 4000));
        var emojis = new CreateScanRequest(InputType.Text, string.Concat(Enumerable.Repeat(Emoji, 4000)));

        Validator.Validate(exact).IsValid.Should().BeTrue();
        Validator.Validate(emojis).IsValid.Should().BeTrue();
    }

    [Fact]
    public void Text_over_4000_code_points_is_rejected_in_both_languages()
    {
        var request = new CreateScanRequest(InputType.Text, new string('a', 4001));

        var ar = InCulture("ar", () => Validator.Validate(request).Errors.Single(e => e.PropertyName == "Content").ErrorMessage);
        var en = InCulture("en", () => Validator.Validate(request).Errors.Single(e => e.PropertyName == "Content").ErrorMessage);

        ar.Should().Contain("4000");
        en.Should().Contain("4000");
        ar.Should().NotBe(en);
    }

    [Theory]
    [InlineData("http://example.com")]
    [InlineData("https://example.com/path?a=1&b=2")]
    public void Valid_http_and_https_links_pass(string url)
    {
        Validator.Validate(new CreateScanRequest(InputType.Link, url)).IsValid.Should().BeTrue();
    }

    [Fact]
    public void Link_at_2048_passes_and_2049_fails()
    {
        var prefix = "https://example.com/";
        var exact = prefix + new string('x', 2048 - prefix.Length);
        var tooLong = exact + "x";

        Validator.Validate(new CreateScanRequest(InputType.Link, exact)).IsValid.Should().BeTrue();
        Validator.Validate(new CreateScanRequest(InputType.Link, tooLong)).IsValid.Should().BeFalse();
    }

    [Theory]
    [InlineData("ftp://example.com")]
    [InlineData("javascript:alert(1)")]
    [InlineData("https://user:pass@example.com/path")]
    [InlineData("https://example.com/has space")]
    [InlineData("/relative/path")]
    [InlineData("not a url")]
    public void Invalid_links_are_rejected(string url)
    {
        var result = Validator.Validate(new CreateScanRequest(InputType.Link, url));

        result.IsValid.Should().BeFalse();
        result.Errors.Should().Contain(e => e.PropertyName == "Content");
    }

    [Fact]
    public void Image_input_type_is_rejected_on_text_link_endpoint()
    {
        var request = new CreateScanRequest(InputType.Image, "anything");

        var ar = InCulture("ar", () => Validator.Validate(request).Errors.Single(e => e.PropertyName == "InputType").ErrorMessage);
        var en = InCulture("en", () => Validator.Validate(request).Errors.Single(e => e.PropertyName == "InputType").ErrorMessage);

        ar.Should().NotBe(en);
    }

    [Theory]
    [InlineData("")]
    [InlineData("   ")]
    public void Blank_content_is_rejected(string content)
    {
        Action act = () => Validator.EnsureValid(new CreateScanRequest(InputType.Text, content));

        act.Should().Throw<ValidationFailedException>()
            .Which.Details.Should().Contain(d => d.Field == "content");
    }
}