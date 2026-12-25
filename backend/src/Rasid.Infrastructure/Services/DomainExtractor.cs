using System.Globalization;
using Nager.PublicSuffix;
using Nager.PublicSuffix.RuleProviders;
using Rasid.Application.Interfaces;

namespace Rasid.Infrastructure.Services;

/// <summary>
/// Registrable domain by the Public Suffix List file shipped with the app, private section included (D32).
/// Nothing is downloaded at runtime. No logger on purpose: links are user content.
/// </summary>
public sealed class DomainExtractor : IDomainExtractor
{
    private const int MaxDomainLength = 253;

    private readonly DomainParser _parser;
    private readonly IdnMapping _idn = new();

    public DomainExtractor()
        : this(Path.Combine(AppContext.BaseDirectory, "Data", "public_suffix_list.dat"))
    {
    }

    private DomainExtractor(string listPath)
    {
        var rules = new LocalFileRuleProvider(listPath);
        rules.BuildAsync().GetAwaiter().GetResult();
        _parser = new DomainParser(rules);
    }

    public string? ExtractRegistrableDomain(string? link)
    {
        if (string.IsNullOrWhiteSpace(link))
        {
            return null;
        }

        var text = link.Trim();

        // Links read from a message often have no scheme ("www.example.com/x").
        var hasScheme = text.Contains("://", StringComparison.Ordinal);

        if (!Uri.TryCreate(hasScheme ? text : "http://" + text, UriKind.Absolute, out var uri)
            // Without a scheme, "@" means an email address or "mailto:", not a link.
            || (!hasScheme && uri.UserInfo.Length > 0)
            || (uri.Scheme != Uri.UriSchemeHttp && uri.Scheme != Uri.UriSchemeHttps)
            || uri.HostNameType != UriHostNameType.Dns)
        {
            return null;
        }

        try
        {
            var registrable = _parser.Parse(uri.Host)?.RegistrableDomain;

            if (string.IsNullOrEmpty(registrable))
            {
                return null;
            }

            var ascii = _idn.GetAscii(registrable).ToLowerInvariant();

            return ascii.Length <= MaxDomainLength ? ascii : null;
        }
        catch (Exception exception) when (exception is ArgumentException or Nager.PublicSuffix.Exceptions.ParseException)
        {
            return null;
        }
    }
}
