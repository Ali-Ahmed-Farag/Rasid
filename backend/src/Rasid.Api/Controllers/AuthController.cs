using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Rasid.Api.Extensions;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Interfaces;
using Rasid.Application.Security;

namespace Rasid.Api.Controllers;

[ApiController]
[Route("api/auth")]
[Produces("application/json")]
public sealed class AuthController : ControllerBase
{
    private readonly IAuthService _auth;

    public AuthController(IAuthService auth)
    {
        _auth = auth;
    }

    /// <summary>تسجيل حساب جديد (دور User). 409 لو الإيميل مستخدم.</summary>
    [HttpPost("register")]
    [RateLimit(RateLimitKind.Register)]
    [AllowAnonymous]
    [ProducesResponseType(typeof(AuthResponse), StatusCodes.Status201Created)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status409Conflict)]
    public async Task<IActionResult> Register([FromBody] RegisterRequest request, CancellationToken cancellationToken)
    {
        var response = await _auth.RegisterAsync(request, cancellationToken);

        return StatusCode(StatusCodes.Status201Created, response);
    }

    /// <summary>دخول. بيانات غلط = 401 برسالة موحدة.</summary>
    [HttpPost("login")]
    [RateLimit(RateLimitKind.Login)]
    [AllowAnonymous]
    [ProducesResponseType(typeof(AuthResponse), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    public async Task<IActionResult> Login([FromBody] LoginRequest request, CancellationToken cancellationToken)
    {
        return Ok(await _auth.LoginAsync(request, cancellationToken));
    }

    /// <summary>تجديد الجلسة مع تدوير الرمز. رمز ملغي أو مستخدم قبل كده = 401 وإبطال كل الجلسات.</summary>
    [HttpPost("refresh")]
    [RateLimit(RateLimitKind.Refresh)]
    [AllowAnonymous]
    [ProducesResponseType(typeof(TokenResponse), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    public async Task<IActionResult> Refresh([FromBody] RefreshRequest request, CancellationToken cancellationToken)
    {
        return Ok(await _auth.RefreshAsync(request, cancellationToken));
    }

    /// <summary>خروج: بيبطّل الجلسة الحالية.</summary>
    [HttpPost("logout")]
    [Authorize(Policy = Permissions.Session)]
    [ProducesResponseType(StatusCodes.Status204NoContent)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status400BadRequest)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    public async Task<IActionResult> Logout([FromBody] LogoutRequest request, CancellationToken cancellationToken)
    {
        await _auth.LogoutAsync(request, cancellationToken);

        return NoContent();
    }

    /// <summary>بيانات المستخدم الحالي.</summary>
    [HttpGet("me")]
    [Authorize(Policy = Permissions.Session)]
    [ProducesResponseType(typeof(UserDto), StatusCodes.Status200OK)]
    [ProducesResponseType(typeof(ApiError), StatusCodes.Status401Unauthorized)]
    public async Task<IActionResult> Me(CancellationToken cancellationToken)
    {
        return Ok(await _auth.GetMeAsync(cancellationToken));
    }
}
