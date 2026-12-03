using FluentValidation.TestHelper;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Validators;

namespace Rasid.Application.Tests;

public class LoginRequestValidatorTests
{
    private static readonly LoginRequestValidator Validator = new();

    [Fact]
    public void Valid_request_passes()
    {
        Validator.TestValidate(new LoginRequest("ali@example.com", "Passw0rdX")).ShouldNotHaveAnyValidationErrors();
    }

    [Theory]
    [InlineData("")]
    [InlineData("nope")]
    [InlineData("   ")]
    public void Invalid_email_is_rejected(string email)
    {
        Validator.TestValidate(new LoginRequest(email, "Passw0rdX")).ShouldHaveValidationErrorFor(x => x.Email);
    }

    [Fact]
    public void Empty_password_is_rejected()
    {
        Validator.TestValidate(new LoginRequest("ali@example.com", "")).ShouldHaveValidationErrorFor(x => x.Password);
    }

    [Fact]
    public void Password_longer_than_64_is_rejected()
    {
        Validator.TestValidate(new LoginRequest("ali@example.com", new string('a', 65)))
            .ShouldHaveValidationErrorFor(x => x.Password);
    }

    [Fact]
    public void Password_policy_is_not_applied_on_login()
    {
        Validator.TestValidate(new LoginRequest("ali@example.com", "weak")).ShouldNotHaveAnyValidationErrors();
    }
}

public class RefreshRequestValidatorTests
{
    private static readonly RefreshRequestValidator Validator = new();

    [Fact]
    public void Valid_request_passes()
    {
        Validator.TestValidate(new RefreshRequest("q8Zt1vToken")).ShouldNotHaveAnyValidationErrors();
    }

    [Theory]
    [InlineData("")]
    [InlineData("  ")]
    public void Empty_token_is_rejected(string token)
    {
        Validator.TestValidate(new RefreshRequest(token)).ShouldHaveValidationErrorFor(x => x.RefreshToken);
    }

    [Fact]
    public void Oversized_token_is_rejected()
    {
        Validator.TestValidate(new RefreshRequest(new string('a', RefreshRequestValidator.MaxTokenLength + 1)))
            .ShouldHaveValidationErrorFor(x => x.RefreshToken);
    }
}

public class LogoutRequestValidatorTests
{
    private static readonly LogoutRequestValidator Validator = new();

    [Fact]
    public void Request_without_device_passes()
    {
        Validator.TestValidate(new LogoutRequest("token")).ShouldNotHaveAnyValidationErrors();
    }

    [Fact]
    public void Request_with_device_passes()
    {
        Validator.TestValidate(new LogoutRequest("token", Guid.NewGuid())).ShouldNotHaveAnyValidationErrors();
    }

    [Fact]
    public void Empty_token_is_rejected()
    {
        Validator.TestValidate(new LogoutRequest("")).ShouldHaveValidationErrorFor(x => x.RefreshToken);
    }

    [Fact]
    public void Empty_device_guid_is_rejected()
    {
        Validator.TestValidate(new LogoutRequest("token", Guid.Empty)).ShouldHaveValidationErrorFor(x => x.DeviceId);
    }
}
