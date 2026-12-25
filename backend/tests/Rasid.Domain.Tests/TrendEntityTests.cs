using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Domain.Tests;

public class TrendEntityTests
{
    private static readonly DateTime Now = new(2026, 12, 25, 23, 59, 59, DateTimeKind.Utc);

    [Fact]
    public void A_fact_takes_the_utc_day_of_completion()
    {
        var fact = ScanTrendFact.Create(Now, Category.Scam, Verdict.Dangerous, "example.com");

        fact.Day.Should().Be(new DateOnly(2026, 12, 25));
        fact.Domain.Should().Be("example.com");
    }

    [Fact]
    public void Only_an_unsure_fact_can_have_no_category()
    {
        ScanTrendFact.Create(Now, null, Verdict.Unsure, null).Category.Should().BeNull();

        var act = () => ScanTrendFact.Create(Now, null, Verdict.Safe, null);

        act.Should().Throw<ArgumentException>();
    }

    [Theory]
    [InlineData(0)]
    [InlineData(254)]
    public void A_fact_rejects_a_domain_with_a_bad_length(int length)
    {
        var act = () => ScanTrendFact.Create(Now, Category.Scam, Verdict.Dangerous, new string('a', length));

        act.Should().Throw<ArgumentException>();
    }

    [Theory]
    [InlineData("v1", 63)]
    [InlineData("v1", 65)]
    [InlineData("", 64)]
    [InlineData("12345678901", 64)]
    public void The_ledger_rejects_a_bad_key(string version, int length)
    {
        var act = () => TrendIngestionLedger.Create(version, new string('a', length), Now);

        act.Should().Throw<ArgumentException>();
    }

    [Fact]
    public void Daily_counts_reject_impossible_numbers()
    {
        var day = DateOnly.FromDateTime(Now);

        var negative = () => TrendDailyCategoryCount.Create(day, null, -1);
        var zero = () => TrendDailyDomainCount.Create(day, "example.com", 0);

        negative.Should().Throw<ArgumentOutOfRangeException>();
        zero.Should().Throw<ArgumentOutOfRangeException>();
    }
}
