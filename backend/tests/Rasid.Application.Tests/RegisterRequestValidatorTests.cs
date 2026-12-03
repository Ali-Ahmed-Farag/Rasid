using FluentValidation.TestHelper;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Validators;

namespace Rasid.Application.Tests;

public class RegisterRequestValidatorTests
{
    private static readonly RegisterRequestValidator Validator = new();

    private static RegisterRequest Valid() => new("ali@example.com", "Passw0rdX", "Ali");

    [Fact]
    public void Valid_request_passes()
    {
        Validator.TestValidate(Valid()).ShouldNotHaveAnyValidationErrors();
    }

    [Theory]
    [InlineData("")]
    [InlineData("   ")]
    [InlineData("plainaddress")]
    [InlineData("@no-local.com")]
    public void Invalid_email_is_rejected(string email)
    {
        Validator.TestValidate(Valid() with { Email = email }).ShouldHaveValidationErrorFor(x => x.Email);
    }

    [Fact]
    public void Email_longer_than_256_is_rejected()
    {
        var email = new string('a', 245) + "@example.com"; // 257 حرف

        Validator.TestValidate(Valid() with { Email = email }).ShouldHaveValidationErrorFor(x => x.Email);
    }

    [Fact]
    public void Email_of_exactly_256_is_accepted()
    {
        var email = new string('a', 244) + "@example.com"; // 256 حرف

        Validator.TestValidate(Valid() with { Email = email }).ShouldNotHaveValidationErrorFor(x => x.Email);
    }

    [Theory]
    [InlineData("")]
    [InlineData("short1A")]
    [InlineData("12345678")]
    [InlineData("abcdefgh")]
    public void Weak_password_is_rejected(string password)
    {
        Validator.TestValidate(Valid() with { Password = password }).ShouldHaveValidationErrorFor(x => x.Password);
    }

    [Fact]
    public void Password_longer_than_64_is_rejected()
    {
        var password = new string('a', 64) + "1";

        Validator.TestValidate(Valid() with { Password = password }).ShouldHaveValidationErrorFor(x => x.Password);
    }

    [Theory]
    [InlineData("")]
    [InlineData(" ")]
    [InlineData("a")]
    [InlineData(" a ")]
    public void Invalid_display_name_is_rejected(string displayName)
    {
        Validator.TestValidate(Valid() with { DisplayName = displayName }).ShouldHaveValidationErrorFor(x => x.DisplayName);
    }

    [Fact]
    public void Display_name_longer_than_60_is_rejected()
    {
        Validator.TestValidate(Valid() with { DisplayName = new string('a', 61) })
            .ShouldHaveValidationErrorFor(x => x.DisplayName);
    }

    [Fact]
    public void Display_name_boundaries_2_and_60_are_accepted()
    {
        Validator.TestValidate(Valid() with { DisplayName = "ab" }).ShouldNotHaveValidationErrorFor(x => x.DisplayName);
        Validator.TestValidate(Valid() with { DisplayName = new string('a', 60) })
            .ShouldNotHaveValidationErrorFor(x => x.DisplayName);
    }
}
