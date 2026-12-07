using System.IdentityModel.Tokens.Jwt;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Security.Claims;
using System.Text;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.IdentityModel.Tokens;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Api.IntegrationTests.TestSupport;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public class AuthApiTests
{
    private const string Password = "Passw0rdX";

    private readonly SqlServerFixture _fixture;

    public AuthApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    // ================= helpers =================

    private static string UniqueEmail() => $"{Guid.NewGuid():N}@example.com";

    private async Task<HttpClient> ClientAsync() => (await _fixture.GetSharedApiAsync()).CreateClient();

    private static async Task<AuthResponse> RegisterAsync(HttpClient client, string? email = null)
    {
        var response = await client.PostAsJsonAsync(
            "/api/auth/register",
            new RegisterRequest(email ?? UniqueEmail(), Password, "Ali"));

        response.StatusCode.Should().Be(HttpStatusCode.Created);

        return (await response.Content.ReadFromJsonAsync<AuthResponse>())!;
    }

    private static async Task<HttpResponseMessage> SendAsync(
        HttpClient client,
        HttpMethod method,
        string url,
        string? token,
        object? body = null)
    {
        var request = new HttpRequestMessage(method, url);

        if (token is not null)
        {
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
        }

        if (body is not null)
        {
            request.Content = JsonContent.Create(body);
        }

        return await client.SendAsync(request);
    }

    private static async Task<ApiError> ReadErrorAsync(HttpResponseMessage response) =>
        (await response.Content.ReadFromJsonAsync<ApiError>())!;

    private async Task WithDbAsync(Func<IAppDbContext, Task> action)
    {
        var factory = await _fixture.GetSharedApiAsync();
        using var scope = factory.Services.CreateScope();

        await action(scope.ServiceProvider.GetRequiredService<IAppDbContext>());
    }

    /// <summary>مستخدم بدور معيّن (من غير ما نعدي على التسجيل اللي بيطلع User دايمًا).</summary>
    private async Task<(Guid UserId, string Email)> CreateUserAsync(UserRole role)
    {
        var factory = await _fixture.GetSharedApiAsync();
        using var scope = factory.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
        var passwords = scope.ServiceProvider.GetRequiredService<IPasswordService>();

        var email = UniqueEmail();
        var user = User.CreateWithRole(email, "Test", passwords.Hash(Password), role, DateTime.UtcNow);

        db.Users.Add(user);
        await db.SaveChangesAsync();

        return (user.Id, email);
    }

    private async Task<AuthResponse> LoginAsync(string email)
    {
        var client = await ClientAsync();
        var response = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, Password));

        response.StatusCode.Should().Be(HttpStatusCode.OK);

        return (await response.Content.ReadFromJsonAsync<AuthResponse>())!;
    }

    private async Task<string> LoginTokenAsync(UserRole role)
    {
        var (_, email) = await CreateUserAsync(role);

        return (await LoginAsync(email)).AccessToken;
    }

    private static string MakeToken(
        Guid userId,
        DateTime expires,
        string? key = null,
        string issuer = "rasid",
        string audience = "rasid-clients")
    {
        var credentials = new SigningCredentials(
            new SymmetricSecurityKey(Encoding.UTF8.GetBytes(key ?? AuthApiFactory.SigningKey)),
            SecurityAlgorithms.HmacSha256);

        var claims = new[]
        {
            new Claim("sub", userId.ToString()),
            new Claim("role", "User"),
            new Claim("sid", Guid.NewGuid().ToString()),
            new Claim("jti", Guid.NewGuid().ToString()),
        };

        var token = new JwtSecurityToken(issuer, audience, claims, expires.AddMinutes(-15), expires, credentials);

        return new JwtSecurityTokenHandler().WriteToken(token);
    }

    // ================= المسار الكامل =================

    [Fact]
    public async Task Full_session_flow_register_login_me_refresh_logout()
    {
        var client = await ClientAsync();
        var email = UniqueEmail();

        var registered = await RegisterAsync(client, email);
        registered.User.Email.Should().Be(email);

        var loginResponse = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, Password));
        loginResponse.StatusCode.Should().Be(HttpStatusCode.OK);
        loginResponse.Headers.CacheControl!.NoStore.Should().BeTrue();
        var login = (await loginResponse.Content.ReadFromJsonAsync<AuthResponse>())!;

        var meResponse = await SendAsync(client, HttpMethod.Get, "/api/auth/me", login.AccessToken);
        meResponse.StatusCode.Should().Be(HttpStatusCode.OK);
        var me = (await meResponse.Content.ReadFromJsonAsync<UserDto>())!;
        me.Id.Should().Be(registered.User.Id);
        me.Email.Should().Be(email);
        me.Role.Should().Be("User");

        var refreshResponse = await client.PostAsJsonAsync("/api/auth/refresh", new RefreshRequest(login.RefreshToken));
        refreshResponse.StatusCode.Should().Be(HttpStatusCode.OK);
        var refreshed = (await refreshResponse.Content.ReadFromJsonAsync<TokenResponse>())!;
        refreshed.RefreshToken.Should().NotBe(login.RefreshToken);
        refreshed.ExpiresInSeconds.Should().Be(900);

        var logout = await SendAsync(
            client,
            HttpMethod.Post,
            "/api/auth/logout",
            refreshed.AccessToken,
            new LogoutRequest(refreshed.RefreshToken));
        logout.StatusCode.Should().Be(HttpStatusCode.NoContent);

        var afterLogout = await client.PostAsJsonAsync("/api/auth/refresh", new RefreshRequest(refreshed.RefreshToken));
        afterLogout.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    // ================= 401 =================

    [Fact]
    public async Task Me_without_a_token_is_401_in_the_unified_error_shape()
    {
        var client = await ClientAsync();

        var response = await client.GetAsync("/api/auth/me");

        response.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        response.Headers.WwwAuthenticate.Should().Contain(h => h.Scheme == "Bearer");

        var error = await ReadErrorAsync(response);
        error.Code.Should().Be(ErrorCodes.Unauthorized);
        error.Message.Should().NotBeNullOrWhiteSpace();
        error.TraceId.Should().NotBeNullOrWhiteSpace();
    }

    [Fact]
    public async Task A_hand_made_token_with_the_right_key_is_accepted()
    {
        // تحكّم: بيثبت إن MakeToken سليم، فحالات الرفض اللي بعده بتتفشل للسبب الصح.
        var client = await ClientAsync();
        var registered = await RegisterAsync(client);

        var token = MakeToken(registered.User.Id, DateTime.UtcNow.AddMinutes(15));
        var response = await SendAsync(client, HttpMethod.Get, "/api/auth/me", token);

        response.StatusCode.Should().Be(HttpStatusCode.OK);
    }

    [Theory]
    [InlineData("garbage")]
    [InlineData("expired")]
    [InlineData("wrong-key")]
    [InlineData("wrong-issuer")]
    [InlineData("wrong-audience")]
    public async Task Invalid_tokens_are_rejected_with_401(string kind)
    {
        var client = await ClientAsync();
        var userId = (await RegisterAsync(client)).User.Id;
        var valid = DateTime.UtcNow.AddMinutes(15);

        var token = kind switch
        {
            "garbage" => "not.a.jwt",
            "expired" => MakeToken(userId, DateTime.UtcNow.AddMinutes(-5)),
            "wrong-key" => MakeToken(userId, valid, key: new string('x', 32)),
            "wrong-issuer" => MakeToken(userId, valid, issuer: "someone-else"),
            "wrong-audience" => MakeToken(userId, valid, audience: "someone-else"),
            _ => throw new ArgumentOutOfRangeException(nameof(kind)),
        };

        var response = await SendAsync(client, HttpMethod.Get, "/api/auth/me", token);

        response.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        (await ReadErrorAsync(response)).Code.Should().Be(ErrorCodes.Unauthorized);
    }

    [Fact]
    public async Task Wrong_credentials_are_401_with_the_unified_error_shape()
    {
        var client = await ClientAsync();
        var email = UniqueEmail();
        await RegisterAsync(client, email);

        var wrongPassword = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, "Wrong1234"));
        var unknownEmail = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(UniqueEmail(), Password));

        wrongPassword.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        unknownEmail.StatusCode.Should().Be(HttpStatusCode.Unauthorized);

        var first = await ReadErrorAsync(wrongPassword);
        var second = await ReadErrorAsync(unknownEmail);
        first.Code.Should().Be(ErrorCodes.Unauthorized);
        first.Message.Should().Be(second.Message);
    }

    // ================= 400 / 409 =================

    [Fact]
    public async Task Register_with_invalid_input_is_400_with_field_details()
    {
        var client = await ClientAsync();

        var response = await client.PostAsJsonAsync("/api/auth/register", new RegisterRequest("bad", "short", "A"));

        response.StatusCode.Should().Be(HttpStatusCode.BadRequest);
        var error = await ReadErrorAsync(response);
        error.Code.Should().Be(ErrorCodes.ValidationError);
        error.Details!.Select(d => d.Field).Should().BeEquivalentTo(new[] { "email", "password", "displayName" });
    }

    [Fact]
    public async Task Malformed_json_is_400_in_the_unified_error_shape()
    {
        var client = await ClientAsync();
        var content = new StringContent("{not json", Encoding.UTF8, "application/json");

        var response = await client.PostAsync("/api/auth/login", content);

        response.StatusCode.Should().Be(HttpStatusCode.BadRequest);
        var error = await ReadErrorAsync(response);
        error.Code.Should().Be(ErrorCodes.ValidationError);
        error.Details.Should().NotBeNullOrEmpty();
    }

    [Fact]
    public async Task Empty_body_is_400_in_the_unified_error_shape()
    {
        var client = await ClientAsync();
        var content = new StringContent(string.Empty, Encoding.UTF8, "application/json");

        var response = await client.PostAsync("/api/auth/login", content);

        response.StatusCode.Should().Be(HttpStatusCode.BadRequest);
        (await ReadErrorAsync(response)).Code.Should().Be(ErrorCodes.ValidationError);
    }

    [Fact]
    public async Task Missing_fields_reach_the_validators()
    {
        var client = await ClientAsync();
        var content = new StringContent("{}", Encoding.UTF8, "application/json");

        var response = await client.PostAsync("/api/auth/login", content);

        response.StatusCode.Should().Be(HttpStatusCode.BadRequest);
        var error = await ReadErrorAsync(response);
        error.Details!.Select(d => d.Field).Should().BeEquivalentTo(new[] { "email", "password" });
    }

    [Fact]
    public async Task Register_with_a_duplicate_email_is_409()
    {
        var client = await ClientAsync();
        var email = UniqueEmail();
        await RegisterAsync(client, email);

        var response = await client.PostAsJsonAsync("/api/auth/register", new RegisterRequest(email.ToUpperInvariant(), Password, "Ali"));

        response.StatusCode.Should().Be(HttpStatusCode.Conflict);
        (await ReadErrorAsync(response)).Code.Should().Be(ErrorCodes.Conflict);
    }

    // ================= مصفوفة الصلاحيات =================

    [Theory]
    [InlineData(UserRole.User)]
    [InlineData(UserRole.Reviewer)]
    [InlineData(UserRole.Admin)]
    public async Task Me_and_logout_work_for_every_role(UserRole role)
    {
        var (_, email) = await CreateUserAsync(role);
        var login = await LoginAsync(email);
        var client = await ClientAsync();

        var me = await SendAsync(client, HttpMethod.Get, "/api/auth/me", login.AccessToken);
        me.StatusCode.Should().Be(HttpStatusCode.OK);
        (await me.Content.ReadFromJsonAsync<UserDto>())!.Role.Should().Be(role.ToString());

        var logout = await SendAsync(
            client,
            HttpMethod.Post,
            "/api/auth/logout",
            login.AccessToken,
            new LogoutRequest(login.RefreshToken));
        logout.StatusCode.Should().Be(HttpStatusCode.NoContent);
    }

    public static TheoryData<string, UserRole, HttpStatusCode> PolicyMatrix() => new()
    {
        { "session", UserRole.User, HttpStatusCode.OK },
        { "session", UserRole.Reviewer, HttpStatusCode.OK },
        { "session", UserRole.Admin, HttpStatusCode.OK },
        { "own", UserRole.User, HttpStatusCode.OK },
        { "own", UserRole.Reviewer, HttpStatusCode.Forbidden },
        { "own", UserRole.Admin, HttpStatusCode.Forbidden },
        { "reviewer", UserRole.User, HttpStatusCode.Forbidden },
        { "reviewer", UserRole.Reviewer, HttpStatusCode.OK },
        { "reviewer", UserRole.Admin, HttpStatusCode.Forbidden },
        { "admin", UserRole.User, HttpStatusCode.Forbidden },
        { "admin", UserRole.Reviewer, HttpStatusCode.Forbidden },
        { "admin", UserRole.Admin, HttpStatusCode.OK },
    };

    [Theory]
    [MemberData(nameof(PolicyMatrix))]
    public async Task Policies_allow_exactly_the_expected_roles(string probe, UserRole role, HttpStatusCode expected)
    {
        var token = await LoginTokenAsync(role);
        var client = await ClientAsync();

        var response = await SendAsync(client, HttpMethod.Get, $"/test/policy/{probe}", token);

        response.StatusCode.Should().Be(expected);
    }

    [Theory]
    [InlineData("session")]
    [InlineData("own")]
    [InlineData("reviewer")]
    [InlineData("admin")]
    public async Task Every_policy_requires_a_token(string probe)
    {
        var client = await ClientAsync();

        var response = await client.GetAsync($"/test/policy/{probe}");

        response.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    [Fact]
    public async Task Forbidden_responses_use_the_unified_error_shape()
    {
        var token = await LoginTokenAsync(UserRole.User);
        var client = await ClientAsync();

        var response = await SendAsync(client, HttpMethod.Get, "/test/policy/admin", token);

        response.StatusCode.Should().Be(HttpStatusCode.Forbidden);
        var error = await ReadErrorAsync(response);
        error.Code.Should().Be(ErrorCodes.Forbidden);
        error.TraceId.Should().NotBeNullOrWhiteSpace();
    }

    // ================= الدور والحالة من الـ DB (BD-73) =================

    [Fact]
    public async Task Role_changes_in_the_database_apply_immediately_to_existing_tokens()
    {
        var (userId, email) = await CreateUserAsync(UserRole.User);
        var token = (await LoginAsync(email)).AccessToken;
        var client = await ClientAsync();

        (await SendAsync(client, HttpMethod.Get, "/test/policy/admin", token)).StatusCode
            .Should().Be(HttpStatusCode.Forbidden);

        await WithDbAsync(async db =>
        {
            var user = await db.Users.SingleAsync(u => u.Id == userId);
            user.ChangeRole(UserRole.Admin, DateTime.UtcNow);
            await db.SaveChangesAsync();
        });

        (await SendAsync(client, HttpMethod.Get, "/test/policy/admin", token)).StatusCode
            .Should().Be(HttpStatusCode.OK);

        await WithDbAsync(async db =>
        {
            var user = await db.Users.SingleAsync(u => u.Id == userId);
            user.ChangeRole(UserRole.User, DateTime.UtcNow);
            await db.SaveChangesAsync();
        });

        (await SendAsync(client, HttpMethod.Get, "/test/policy/admin", token)).StatusCode
            .Should().Be(HttpStatusCode.Forbidden);
    }

    [Fact]
    public async Task A_disabled_user_is_rejected_even_with_a_valid_token()
    {
        var (userId, email) = await CreateUserAsync(UserRole.User);
        var token = (await LoginAsync(email)).AccessToken;
        var client = await ClientAsync();

        await WithDbAsync(async db =>
            await db.Database.ExecuteSqlInterpolatedAsync($"UPDATE Users SET Status = N'Disabled' WHERE Id = {userId}"));

        var me = await SendAsync(client, HttpMethod.Get, "/api/auth/me", token);
        var login = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, Password));

        me.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        login.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    [Fact]
    public async Task A_deleted_user_is_rejected_even_with_a_valid_token()
    {
        var (userId, email) = await CreateUserAsync(UserRole.User);
        var token = (await LoginAsync(email)).AccessToken;
        var client = await ClientAsync();

        await WithDbAsync(async db =>
        {
            db.Users.Remove(await db.Users.SingleAsync(u => u.Id == userId));
            await db.SaveChangesAsync();
        });

        var me = await SendAsync(client, HttpMethod.Get, "/api/auth/me", token);

        me.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }
}
