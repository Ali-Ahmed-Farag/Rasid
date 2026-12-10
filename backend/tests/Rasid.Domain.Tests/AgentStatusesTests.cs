using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;

namespace Rasid.Domain.Tests;

public class AgentStatusesTests
{
    [Fact]
    public void The_presets_set_all_four_agents()
    {
        AgentStatuses.AllPending.Should().Be(AgentStatuses.All(AgentStatus.Pending));
        AgentStatuses.AllRunning.Should().Be(AgentStatuses.All(AgentStatus.Running));
        AgentStatuses.AllSkipped.Should().Be(AgentStatuses.All(AgentStatus.Skipped));
    }

    [Theory]
    [InlineData(AgentStatus.Succeeded, true)]
    [InlineData(AgentStatus.Failed, true)]
    [InlineData(AgentStatus.Skipped, true)]
    [InlineData(AgentStatus.Pending, false)]
    [InlineData(AgentStatus.Running, false)]
    public void IsFinal_depends_on_every_agent(AgentStatus status, bool expected)
    {
        AgentStatuses.All(status).IsFinal.Should().Be(expected);
    }

    [Fact]
    public void A_mix_of_final_states_is_final()
    {
        var mixed = new AgentStatuses(AgentStatus.Succeeded, AgentStatus.Skipped, AgentStatus.Failed, AgentStatus.Succeeded);

        mixed.IsFinal.Should().BeTrue();
    }

    [Fact]
    public void One_unfinished_agent_makes_the_whole_set_not_final()
    {
        var mixed = new AgentStatuses(AgentStatus.Succeeded, AgentStatus.Succeeded, AgentStatus.Succeeded, AgentStatus.Running);

        mixed.IsFinal.Should().BeFalse();
    }
}