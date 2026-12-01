using Rasid.Domain.Common;

namespace Rasid.Domain.Tests;

public class BaseEntityTests
{
    private sealed class TestEntity : BaseEntity;

    [Fact]
    public void New_entity_gets_a_non_empty_id()
    {
        var entity = new TestEntity();

        entity.Id.Should().NotBe(Guid.Empty);
    }

    [Fact]
    public void Two_entities_get_different_ids()
    {
        var a = new TestEntity();
        var b = new TestEntity();

        a.Id.Should().NotBe(b.Id);
    }
}