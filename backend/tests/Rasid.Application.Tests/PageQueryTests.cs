using Rasid.Application.Common;

namespace Rasid.Application.Tests;

public sealed class PageQueryTests
{
    [Theory]
    [InlineData(1, 20, 0)]
    [InlineData(3, 20, 40)]
    [InlineData(int.MaxValue, 1, int.MaxValue - 1)]
    [InlineData(int.MaxValue, 50, int.MaxValue)]
    public void Offset_never_overflows(int page, int pageSize, int expected)
    {
        new PageQuery(page, pageSize).Offset.Should().Be(expected);
    }
}
