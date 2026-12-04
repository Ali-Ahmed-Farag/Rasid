using Rasid.Infrastructure.Services;

namespace Rasid.Infrastructure.Tests;

public class PasswordServiceTests
{
    private static readonly PasswordService Service = new();

    [Fact]
    public void Hash_is_not_the_password_and_does_not_contain_it()
    {
        var hash = Service.Hash("Passw0rdX");

        hash.Should().NotBe("Passw0rdX");
        hash.Should().NotContain("Passw0rdX");
    }

    [Fact]
    public void Correct_password_verifies()
    {
        var hash = Service.Hash("Passw0rdX");

        Service.Verify(hash, "Passw0rdX").Should().BeTrue();
    }

    [Fact]
    public void Wrong_password_is_rejected()
    {
        var hash = Service.Hash("Passw0rdX");

        Service.Verify(hash, "passw0rdx").Should().BeFalse();
        Service.Verify(hash, "Passw0rdY").Should().BeFalse();
    }

    [Fact]
    public void Same_password_hashes_differently_each_time()
    {
        Service.Hash("Passw0rdX").Should().NotBe(Service.Hash("Passw0rdX"));
    }

    [Fact]
    public void Arabic_password_round_trips()
    {
        var hash = Service.Hash("كلمةسر12345");

        Service.Verify(hash, "كلمةسر12345").Should().BeTrue();
    }

    [Theory]
    [InlineData("not-a-valid-hash!!")]
    [InlineData("")]
    public void Malformed_hash_verifies_as_false_instead_of_throwing(string hash)
    {
        Service.Verify(hash, "Passw0rdX").Should().BeFalse();
    }
}
