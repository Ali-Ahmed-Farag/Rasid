using Rasid.Infrastructure.Services;

namespace Rasid.Infrastructure.Tests;

public sealed class DomainExtractorTests
{
    private static readonly DomainExtractor Extractor = new();

    [Theory]
    [InlineData("https://www.example.com/path?q=1", "example.com")]
    [InlineData("HTTP://Login.Bank.Example.COM.EG:8443/x", "example.com.eg")]
    [InlineData("www.example.co.uk/x", "example.co.uk")]
    [InlineData("https://scam-page.vercel.app/a", "scam-page.vercel.app")]
    [InlineData("https://someone.github.io", "someone.github.io")]
    [InlineData("https://user@evil.example.com.", "example.com")]
    [InlineData("https://www.bücher.de", "xn--bcher-kva.de")]
    [InlineData("https://www.xn--bcher-kva.de", "xn--bcher-kva.de")]
    [InlineData("http://موقع.مصر/x", "xn--4gbrim.xn--wgbh1c")]
    public void A_link_is_reduced_to_its_registrable_domain(string link, string expected)
    {
        Extractor.ExtractRegistrableDomain(link).Should().Be(expected);
    }

    [Theory]
    [InlineData("http://192.168.1.10/login")]
    [InlineData("http://[2001:db8::1]/")]
    [InlineData("http://2130706433/")]
    [InlineData("http://localhost:5000")]
    [InlineData("https://intranet.notarealtld")]
    [InlineData("https://github.io")]
    [InlineData("https://com.eg")]
    [InlineData("ftp://example.com/file")]
    [InlineData("mailto:someone@example.com")]
    [InlineData("someone@example.com")]
    [InlineData("http://exa mple.com")]
    [InlineData("https://")]
    [InlineData("   ")]
    [InlineData("")]
    [InlineData(null)]
    public void A_link_without_a_registrable_domain_gives_null(string? link)
    {
        Extractor.ExtractRegistrableDomain(link).Should().BeNull();
    }
}
