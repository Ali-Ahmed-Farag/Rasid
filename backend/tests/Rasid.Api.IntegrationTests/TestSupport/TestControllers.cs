using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Application.Security;

namespace Rasid.Api.IntegrationTests.TestSupport;

// Test-only controllers registered in integration tests.

[ApiController]
[Route("api/ping")]
public sealed class PingController : ControllerBase
{
    [HttpGet]
    public IActionResult Get() => Ok(new { pong = true });
}

[ApiController]
[Route("internal/ping")]
public sealed class InternalPingController : ControllerBase
{
    [HttpGet]
    public IActionResult Get() => Ok(new { pong = true });
}

/// <summary>Probe endpoints for each Permissions policy to test the authorization matrix with real tokens.</summary>
[ApiController]
[Route("test/policy")]
public sealed class PolicyProbeController : ControllerBase
{
    [HttpGet("session")]
    [Authorize(Policy = Permissions.Session)]
    public IActionResult Session() => Ok(new { ok = true });

    [HttpGet("own")]
    [Authorize(Policy = Permissions.OwnResources)]
    public IActionResult Own() => Ok(new { ok = true });

    [HttpGet("reviewer")]
    [Authorize(Policy = Permissions.ReviewerArea)]
    public IActionResult Reviewer() => Ok(new { ok = true });

    [HttpGet("admin")]
    [Authorize(Policy = Permissions.AdminArea)]
    public IActionResult Admin() => Ok(new { ok = true });
}