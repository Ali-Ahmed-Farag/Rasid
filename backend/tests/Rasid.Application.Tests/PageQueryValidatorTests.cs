using System.Globalization;
using Rasid.Application.Common;
using Rasid.Application.Validators;

namespace Rasid.Application.Tests;

public class PageQueryValidatorTests
{
    private static readonly PageQueryValidator Validator = new();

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

    [Theory]
    [InlineData(1, 1)]
    [InlineData(1, 20)]
    [InlineData(5, 50)]
    public void Valid_page_queries_pass(int page, int pageSize)
    {
        Validator.Validate(new PageQuery(page, pageSize)).IsValid.Should().BeTrue();
    }

    [Theory]
    [InlineData(0, 20)]
    [InlineData(-1, 20)]
    public void Page_less_than_one_fails_in_both_languages(int page, int pageSize)
    {
        var query = new PageQuery(page, pageSize);

        var ar = InCulture("ar", () => Validator.Validate(query).Errors.Single(e => e.PropertyName == "Page").ErrorMessage);
        var en = InCulture("en", () => Validator.Validate(query).Errors.Single(e => e.PropertyName == "Page").ErrorMessage);

        ar.Should().NotBe(en);
    }

    [Theory]
    [InlineData(1, 0)]
    [InlineData(1, 51)]
    public void Page_size_outside_1_to_50_fails_in_both_languages(int page, int pageSize)
    {
        var query = new PageQuery(page, pageSize);

        var ar = InCulture("ar", () => Validator.Validate(query).Errors.Single(e => e.PropertyName == "PageSize").ErrorMessage);
        var en = InCulture("en", () => Validator.Validate(query).Errors.Single(e => e.PropertyName == "PageSize").ErrorMessage);

        ar.Should().Contain("50");
        en.Should().Contain("50");
        ar.Should().NotBe(en);
    }
}