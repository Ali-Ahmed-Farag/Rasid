using Rasid.Application.Common;
using Rasid.Application.Common.Exceptions;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Validators;

namespace Rasid.Application.Tests;

public class ValidationExtensionsTests
{
    [Fact]
    public void Valid_request_passes_silently()
    {
        var act = () => new RegisterRequestValidator()
            .EnsureValid(new RegisterRequest("ali@example.com", "Passw0rdX", "Ali"));

        act.Should().NotThrow();
    }

    [Fact]
    public void Invalid_request_throws_with_camel_case_field_names()
    {
        var act = () => new RegisterRequestValidator()
            .EnsureValid(new RegisterRequest("bad", "short", "A"));

        var exception = act.Should().Throw<ValidationFailedException>().Which;

        exception.Code.Should().Be(ErrorCodes.ValidationError);
        exception.Details.Select(d => d.Field).Should().BeEquivalentTo(new[] { "email", "password", "displayName" });
    }
}
