using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Api.Extensions;
using Rasid.Api.Swagger;
using Rasid.Api.Uploads;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Images;
using Rasid.Application.DTOs.Scans;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/scans")]
[Produces("application/json")]
[Authorize(Policy = Permissions.OwnResources)]
public sealed class ScansController : ControllerBase
{
    private readonly IScanService _scans;

    public ScansController(IScanService scans)
    {
        _scans = scans;
    }

    /// <summary>Creates a new text or link scan and enqueues it for background processing.</summary>
    [HttpPost]
    [RateLimit(RateLimitKind.TextScan)]
    [ProducesResponseType(typeof(ScanAcceptedDto), StatusCodes.Status202Accepted)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    public async Task<IActionResult> Create([FromBody] CreateScanRequest request, CancellationToken cancellationToken)
    {
        var accepted = await _scans.CreateAsync(request, cancellationToken);

        return StatusCode(StatusCodes.Status202Accepted, accepted);
    }

    /// <summary>Uploads one image (multipart field "file") and enqueues it for background processing.</summary>
    /// <remarks>The body is read manually (no model binding) so that every rejection uses the API error shape.</remarks>
    [HttpPost("image")]
    [RateLimit(RateLimitKind.ImageScan)]
    [ImageUpload]
    [RequestSizeLimit(RequestBodyLimits.ImageBytes)]
    [ProducesResponseType(typeof(ScanAcceptedDto), StatusCodes.Status202Accepted)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status413PayloadTooLarge)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status415UnsupportedMediaType)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status422UnprocessableEntity)]
    public async Task<IActionResult> CreateImage()
    {
        var cancellationToken = HttpContext.RequestAborted;
        var file = await ImageUploadForm.ReadSingleFileAsync(Request, cancellationToken);

        await using var content = file.OpenReadStream();

        var accepted = await _scans.CreateImageAsync(
            new ImageUpload(content, file.Length, file.ContentType, file.FileName),
            cancellationToken);

        return StatusCode(StatusCodes.Status202Accepted, accepted);
    }

    /// <summary>Returns a single scan owned by the current user.</summary>
    [HttpGet("{id:guid}")]
    [ProducesResponseType(typeof(ScanResultDto), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status404NotFound)]
    public async Task<IActionResult> Get(Guid id, CancellationToken cancellationToken)
    {
        return Ok(await _scans.GetAsync(id, cancellationToken));
    }

    /// <summary>Lists the current user's scans (excluding Cancelled), ordered newest first.</summary>
    [HttpGet]
    [ProducesResponseType(typeof(PagedResult<ScanSummaryDto>), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    public async Task<IActionResult> List(
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = PageQuery.DefaultPageSize,
        CancellationToken cancellationToken = default)
    {
        return Ok(await _scans.ListAsync(new PageQuery(page, pageSize), cancellationToken));
    }

    /// <summary>Cancels the scan job and permanently deletes the scan.</summary>
    [HttpDelete("{id:guid}")]
    [ProducesResponseType(StatusCodes.Status204NoContent)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status404NotFound)]
    public async Task<IActionResult> Delete(Guid id, CancellationToken cancellationToken)
    {
        await _scans.DeleteAsync(id, cancellationToken);

        return NoContent();
    }

    /// <summary>Cancels a Pending or Processing scan. Idempotent on Cancelled; 409 on Completed/Failed.</summary>
    [HttpPost("{id:guid}/cancel")]
    [ProducesResponseType(typeof(ScanResultDto), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status403Forbidden)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status404NotFound)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status409Conflict)]
    public async Task<IActionResult> Cancel(Guid id, CancellationToken cancellationToken)
    {
        return Ok(await _scans.CancelAsync(id, cancellationToken));
    }
}
