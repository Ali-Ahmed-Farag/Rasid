using System.Globalization;
using System.Text.RegularExpressions;
using Rasid.Application.Common;
using Rasid.Application.Localization;

namespace Rasid.Application.Tests;

public class MessagesTests
{
    // العربي = اللغة الـ neutral (الـ InvariantCulture بيرجّع موارد الـ assembly الرئيسية)، والإنجليزي satellite.
    private static IReadOnlyDictionary<string, string> Arabic => Messages.Entries(CultureInfo.InvariantCulture);

    private static IReadOnlyDictionary<string, string> English => Messages.Entries(new CultureInfo("en"));

    private static readonly Regex Placeholder = new(@"\{(\d+)\}", RegexOptions.Compiled);

    private static string Placeholders(string text) =>
        string.Join(",", Placeholder.Matches(text).Select(m => m.Groups[1].Value).Distinct().OrderBy(x => x));

    [Fact]
    public void Both_languages_are_loaded()
    {
        Arabic.Should().NotBeEmpty("ملف Messages.resx لازم يتحمل كـ neutral");
        English.Should().NotBeEmpty("ملف Messages.en.resx لازم يتبني كـ satellite assembly");
    }

    [Fact]
    public void Both_languages_define_exactly_the_same_keys()
    {
        English.Keys.Should().BeEquivalentTo(Arabic.Keys);
    }

    [Fact]
    public void No_message_is_empty_in_either_language()
    {
        Arabic.Where(e => string.IsNullOrWhiteSpace(e.Value)).Select(e => e.Key).Should().BeEmpty();
        English.Where(e => string.IsNullOrWhiteSpace(e.Value)).Select(e => e.Key).Should().BeEmpty();
    }

    [Fact]
    public void Placeholders_match_between_languages()
    {
        foreach (var (key, arabic) in Arabic)
        {
            Placeholders(English[key]).Should().Be(Placeholders(arabic), "key {0}", key);
        }
    }

    [Fact]
    public void English_text_is_never_a_copy_of_the_arabic_text()
    {
        foreach (var (key, arabic) in Arabic)
        {
            English[key].Should().NotBe(arabic, "key {0} غير مترجم", key);
        }
    }

    [Fact]
    public void Every_error_code_has_a_message_in_both_languages()
    {
        foreach (var code in ErrorCodes.All)
        {
            Arabic.Should().ContainKey(MessageKeys.ForCode(code));
            English.Should().ContainKey(MessageKeys.ForCode(code));
        }
    }

    [Fact]
    public void Every_MessageKeys_constant_exists_in_both_languages()
    {
        var keys = typeof(MessageKeys).GetNestedTypes()
            .SelectMany(t => t.GetFields())
            .Where(f => f.IsLiteral && f.FieldType == typeof(string))
            .Select(f => (string)f.GetRawConstantValue()!)
            .ToArray();

        keys.Should().NotBeEmpty();

        foreach (var key in keys)
        {
            Arabic.Should().ContainKey(key);
            English.Should().ContainKey(key);
        }
    }

    [Fact]
    public void Arabic_is_the_default_and_english_variants_resolve_to_english()
    {
        var arabic = Arabic[ErrorCodes.Forbidden];
        var english = English[ErrorCodes.Forbidden];

        Messages.Get(ErrorCodes.Forbidden, new CultureInfo("ar")).Should().Be(arabic);
        Messages.Get(ErrorCodes.Forbidden, new CultureInfo("ar-EG")).Should().Be(arabic);
        Messages.Get(ErrorCodes.Forbidden, new CultureInfo("fr")).Should().Be(arabic, "أي لغة غير مدعومة ترجع للعربي");
        Messages.Get(ErrorCodes.Forbidden, new CultureInfo("en")).Should().Be(english);
        Messages.Get(ErrorCodes.Forbidden, new CultureInfo("en-US")).Should().Be(english);
        Messages.Get(ErrorCodes.Forbidden, new CultureInfo("en-GB")).Should().Be(english);
    }

    [Fact]
    public void Format_fills_placeholders_in_the_current_ui_language()
    {
        var original = CultureInfo.CurrentUICulture;

        try
        {
            CultureInfo.CurrentUICulture = new CultureInfo("en");
            Messages.Format(MessageKeys.Validation.PasswordMinLength, 8).Should().Be("Password must be at least 8 characters.");

            CultureInfo.CurrentUICulture = new CultureInfo("ar");
            Messages.Format(MessageKeys.Validation.PasswordMinLength, 8).Should().Be("كلمة السر لازم تكون 8 حروف على الأقل.");
        }
        finally
        {
            CultureInfo.CurrentUICulture = original;
        }
    }

    [Fact]
    public void A_missing_key_returns_the_key_itself_instead_of_throwing()
    {
        Messages.Get("no.such.key").Should().Be("no.such.key");
    }

    [Fact]
    public void Supported_languages_are_arabic_and_english_with_arabic_as_default()
    {
        Languages.Supported.Should().Equal("ar", "en");
        Languages.Default.Should().Be("ar");
    }
}