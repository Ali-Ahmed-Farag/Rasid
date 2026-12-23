using Rasid.Application.DTOs.Users;

namespace Rasid.Application.Interfaces;

public interface IUserDataDeletionService
{
    /// <summary>Deletes the current user account and all data that was not ingested.</summary>
    Task<DeleteMyDataResponse> DeleteAsync(DeleteMyDataRequest request, CancellationToken cancellationToken = default);
}
