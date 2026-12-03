using Rasid.Application.Services;

namespace Rasid.Application.Tests;

public class PasswordPolicyTests
{
    [Theory]
    [InlineData("Passw0rdX")]
    [InlineData("abcdefg1")]
    [InlineData("1234567a")]
    [InlineData("كلمةسر12345")]
    public void Valid_passwords_are_accepted(string password)
    {
        PasswordPolicy.IsValid(password).Should().BeTrue();
    }

    [Theory]
    [InlineData("")]
    [InlineData("short1A")]
    [InlineData("12345678")]
    [InlineData("abcdefgh")]
    public void Invalid_passwords_are_rejected(string password)
    {
        PasswordPolicy.IsValid(password).Should().BeFalse();
    }

    [Fact]
    public void Null_password_is_rejected()
    {
        PasswordPolicy.IsValid(null).Should().BeFalse();
    }

    [Fact]
    public void Length_boundaries_are_64_inclusive()
    {
        PasswordPolicy.IsValid(new string('a', 63) + "1").Should().BeTrue();
        PasswordPolicy.IsValid(new string('a', 64) + "1").Should().BeFalse();
    }

    [Fact]
    public void Length_boundary_at_8_is_inclusive()
    {
        PasswordPolicy.IsValid("abcdefg1").Should().BeTrue();
        PasswordPolicy.IsValid("abcdef1").Should().BeFalse();
    }
}
