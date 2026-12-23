using Rasid.Application.DTOs.Internal;

namespace Rasid.Application.Interfaces;

public interface IInternalReportsService
{
    Task<AcceptedReportsResult> GetAcceptedAsync(int limit, CancellationToken cancellationToken = default);

    Task SetOutcomeAsync(Guid id, ReportOutcomeRequest request, CancellationToken cancellationToken = default);
}
