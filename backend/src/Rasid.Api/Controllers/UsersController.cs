using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Users;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/users/me")]
[Produces("application/json")]
[Authorize(Policy = Permissions.OwnResources)]
public sealed class UsersController : ControllerBase
{
    private readonly IUserDataDeletionService _deletion;

    public UsersController(IUserDataDeletionService deletion)
    {
        _deletion = deletion;
    }

    /// <summary>Deletes the account and all data that was not ingested. Needs confirmation = true.</summary>
    [HttpDelete("data")]
    [ProducesResponseType(typeof(DeleteMyDataResponse), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status409Conflict)]
    public async Task<IActionResult> DeleteData(
        [FromBody] DeleteMyDataRequest request,
        CancellationToken cancellationToken)
    {
        return Ok(await _deletion.DeleteAsync(request, cancellationToken));
    }
}
