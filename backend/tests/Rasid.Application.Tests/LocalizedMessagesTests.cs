using System.Globalization;
using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Localization;
using Rasid.Application.Validators;

namespace Rasid.Application.Tests;

public class LocalizedMessagesTests
{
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

    private static ValidationFailedException RegisterFailure(string culture) =>
        InCulture(culture, () =>
        {
            try
            {
                new RegisterRequestValidator().EnsureValid(new RegisterRequest("bad", "short", "A"));
            }
            catch (ValidationFailedException ex)
            {
                return ex;
            }

            throw new InvalidOperationException("Expected a validation failure.");
        });

    private static string FirstMessage<T>(string culture, FluentValidation.IValidator<T> validator, T request, string field) =>
        InCulture(culture, () =>
        {
            try
            {
                validator.EnsureValid(request);
            }
            catch (ValidationFailedException ex)
            {
                return ex.Details.Single(d => d.Field == field).Message;
            }

            throw new InvalidOperationException("Expected a validation failure.");
        });

    // ---------- validators ----------

    [Fact]
    public void Validation_messages_follow_the_language_while_codes_and_fields_stay_the_same()
    {
        var arabic = RegisterFailure("ar");
        var english = RegisterFailure("en");

        english.Code.Should().Be(ErrorCodes.ValidationError).And.Be(arabic.Code);
        english.Details.Select(d => d.Field).Should().Equal(arabic.Details.Select(d => d.Field));
        english.Details.Select(d => d.Field).Should().BeEquivalentTo(new[] { "email", "password", "displayName" });

        english.Message.Should().Be("The input is invalid.");
        arabic.Message.Should().Be("المدخلات غير صالحة.");

        for (var i = 0; i < arabic.Details.Count; i++)
        {
            english.Details[i].Message.Should().NotBe(arabic.Details[i].Message, "detail {0}", arabic.Details[i].Field);
        }
    }

    [Fact]
    public void Password_length_message_has_the_number_in_both_languages()
    {
        var request = new RegisterRequest("ali@example.com", "short", "Ali");
        var validator = new RegisterRequestValidator();

        FirstMessage("en", validator, request, "password").Should().Be("Password must be at least 8 characters.");
        FirstMessage("ar", validator, request, "password").Should().Be("كلمة السر لازم تكون 8 حروف على الأقل.");
    }

    [Theory]
    [InlineData("fr")]
    [InlineData("de")]
    [InlineData("ar-EG")]
    public void Unsupported_languages_fall_back_to_arabic(string culture)
    {
        var expected = RegisterFailure("ar").Details.Select(d => d.Message);

        RegisterFailure(culture).Details.Select(d => d.Message).Should().Equal(expected);
    }

    [Theory]
    [InlineData("en-US")]
    [InlineData("en-GB")]
    public void English_variants_get_english(string culture)
    {
        var expected = RegisterFailure("en").Details.Select(d => d.Message);

        RegisterFailure(culture).Details.Select(d => d.Message).Should().Equal(expected);
    }

    [Fact]
    public void Login_refresh_and_logout_validators_are_localized()
    {
        FirstMessage("en", new LoginRequestValidator(), new LoginRequest("ali@example.com", ""), "password")
            .Should().Be("Password is required.");
        FirstMessage("ar", new LoginRequestValidator(), new LoginRequest("ali@example.com", ""), "password")
            .Should().Be("كلمة السر مطلوبة.");

        FirstMessage("en", new RefreshRequestValidator(), new RefreshRequest(""), "refreshToken")
            .Should().Be("Token is required.");
        FirstMessage("ar", new RefreshRequestValidator(), new RefreshRequest(""), "refreshToken")
            .Should().Be("الرمز مطلوب.");

        FirstMessage("en", new LogoutRequestValidator(), new LogoutRequest("token", Guid.Empty), "deviceId")
            .Should().Be("Invalid device identifier.");
        FirstMessage("ar", new LogoutRequestValidator(), new LogoutRequest("token", Guid.Empty), "deviceId")
            .Should().Be("معرّف الجهاز غير صالح.");
    }

    // ---------- exceptions ----------

    [Theory]
    [InlineData("ar")]
    [InlineData("en")]
    public void Default_exception_messages_come_from_the_resources_in_the_current_language(string culture)
    {
        var ui = new CultureInfo(culture);

        InCulture(culture, () => new ForbiddenException().Message).Should().Be(Messages.Get(ErrorCodes.Forbidden, ui));
        InCulture(culture, () => new UnauthorizedException().Message).Should().Be(Messages.Get(ErrorCodes.Unauthorized, ui));
        InCulture(culture, () => new ConflictException().Message).Should().Be(Messages.Get(ErrorCodes.Conflict, ui));
        InCulture(culture, () => new NotFoundException().Message).Should().Be(Messages.Get(ErrorCodes.NotFound, ui));
        InCulture(culture, () => new RateLimitedException(30).Message).Should().Be(Messages.Get(ErrorCodes.RateLimited, ui));
        InCulture(culture, () => new ScrubFailedException().Message).Should().Be(Messages.Get(ErrorCodes.PiiScrubFailed, ui));
        InCulture(culture, () => new ValidationFailedException("field", "msg").Message)
            .Should().Be(Messages.Get(ErrorCodes.ValidationError, ui));
        InCulture(culture, () => new NotFoundException(code: ErrorCodes.ModelQualityUnavailable).Message)
            .Should().Be(Messages.Get(ErrorCodes.ModelQualityUnavailable, ui));
    }

    // The limit comes from configuration (Image:MaxBytes), so the text must not promise a number.
    [Theory]
    [InlineData("ar")]
    [InlineData("en")]
    public void File_too_large_message_does_not_state_a_size(string culture)
    {
        var message = Messages.Get(ErrorCodes.FileTooLarge, new CultureInfo(culture));

        message.Should().NotBe(ErrorCodes.FileTooLarge);
        message.Any(char.IsDigit).Should().BeFalse();
    }

    [Fact]
    public void An_explicit_message_always_wins_over_the_default()
    {
        InCulture("en", () => new ForbiddenException("custom").Message).Should().Be("custom");
        InCulture("en", () => new ConflictException("custom").Message).Should().Be("custom");
        InCulture("en", () => new RateLimitedException(5, "custom").Message).Should().Be("custom");
    }

    [Fact]
    public void Exception_codes_never_change_with_the_language()
    {
        InCulture("en", () => new ForbiddenException().Code).Should().Be(ErrorCodes.Forbidden);
        InCulture("ar", () => new ForbiddenException().Code).Should().Be(ErrorCodes.Forbidden);
        InCulture("en", () => new ScrubFailedException().Code).Should().Be(ErrorCodes.PiiScrubFailed);
    }
}
