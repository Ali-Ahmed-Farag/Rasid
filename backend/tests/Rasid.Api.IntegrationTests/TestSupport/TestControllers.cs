using Microsoft.AspNetCore.Mvc;

namespace Rasid.Api.IntegrationTests.TestSupport;

// Controllers تجريبية بتتسجل في الاختبارات بس (الـ Api نفسه لسه مفيهوش Controllers).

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

[ApiController]
[Route("api/scans/{id}")]
public sealed class ScanProbeController : ControllerBase
{
    [HttpGet]
    public IActionResult Get(string id) => Ok(new { id });
}
