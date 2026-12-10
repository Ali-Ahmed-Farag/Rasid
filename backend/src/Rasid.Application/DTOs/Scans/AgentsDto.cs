using Rasid.Domain.Enums;
using Rasid.Domain.ValueObjects;

namespace Rasid.Application.DTOs.Scans;

public sealed record AgentsDto(
    AgentStatus MessageAnalyzer,
    AgentStatus LinkChecker,
    AgentStatus FactResearcher,
    AgentStatus VerdictWriter)
{
    public static AgentsDto From(AgentStatuses statuses) => new(
        statuses.MessageAnalyzer,
        statuses.LinkChecker,
        statuses.FactResearcher,
        statuses.VerdictWriter);
}