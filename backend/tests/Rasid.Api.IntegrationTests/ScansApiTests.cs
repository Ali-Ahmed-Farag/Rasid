using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.DTOs.Scans;
using Rasid.Application.Interfaces;
using Rasid.Domain.Entities;
using Rasid.Domain.Enums;

namespace Rasid.Api.IntegrationTests;

[Collection(SqlServerCollection.Name)]
public sealed class ScansApiTests
{
    private const string Password = "Passw0rdX";

    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true,
        Converters = { new JsonStringEnumConverter() },
    };

    private readonly SqlServerFixture _fixture;

    public ScansApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    private static string UniqueEmail() => $"{Guid.NewGuid():N}@example.com";

    private async Task<HttpClient> ClientAsync() => (await _fixture.GetSharedApiAsync()).CreateClient();

    private static async Task<AuthResponse> RegisterAsync(HttpClient client)
    {
        var response = await client.PostAsJsonAsync(
            "/api/auth/register",
            new RegisterRequest(UniqueEmail(), Password, "Ali"));

        response.StatusCode.Should().Be(HttpStatusCode.Created);

        return (await response.Content.ReadFromJsonAsync<AuthResponse>(JsonOptions))!;
    }

    private async Task<string> LoginTokenAsync(UserRole role)
    {
        var factory = await _fixture.GetSharedApiAsync();
        var email = UniqueEmail();

        using (var scope = factory.Services.CreateScope())
        {
            var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
            var passwords = scope.ServiceProvider.GetRequiredService<IPasswordService>();
            db.Users.Add(User.CreateWithRole(email, "Test", passwords.Hash(Password), role, DateTime.UtcNow));
            await db.SaveChangesAsync();
        }

        var client = await ClientAsync();
        var login = await client.PostAsJsonAsync("/api/auth/login", new LoginRequest(email, Password));
        login.StatusCode.Should().Be(HttpStatusCode.OK);

        return (await login.Content.ReadFromJsonAsync<AuthResponse>(JsonOptions))!.AccessToken;
    }

    private static async Task<HttpResponseMessage> SendAsync(
        HttpClient client,
        HttpMethod method,
        string url,
        string? token,
        object? body = null,
        string? acceptLanguage = null)
    {
        var request = new HttpRequestMessage(method, url);

        if (token is not null)
        {
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
        }

        if (acceptLanguage is not null)
        {
            request.Headers.AcceptLanguage.ParseAdd(acceptLanguage);
        }

        if (body is not null)
        {
            request.Content = JsonContent.Create(body, options: JsonOptions);
        }

        return await client.SendAsync(request);
    }

    private static async Task<ApiError> ReadErrorAsync(HttpResponseMessage response) =>
        (await response.Content.ReadFromJsonAsync<ApiError>(JsonOptions))!;

    [Fact]
    public async Task Full_scan_flow_create_get_list_cancel_delete()
    {
        var client = await ClientAsync();
        var auth = await RegisterAsync(client);

        // 1) Create -> 202 + Cache-Control: no-store
        var createResponse = await SendAsync(
            client,
            HttpMethod.Post,
            "/api/scans",
            auth.AccessToken,
            new CreateScanRequest(InputType.Text, "suspicious message"));

        createResponse.StatusCode.Should().Be(HttpStatusCode.Accepted);
        createResponse.Headers.CacheControl!.NoStore.Should().BeTrue();

        var accepted = (await createResponse.Content.ReadFromJsonAsync<ScanAcceptedDto>(JsonOptions))!;
        accepted.Status.Should().Be(ScanStatus.Pending);
        accepted.InputType.Should().Be(InputType.Text);

        // 2) Get -> 200 Pending
        var getResponse = await SendAsync(client, HttpMethod.Get, $"/api/scans/{accepted.Id}", auth.AccessToken);
        getResponse.StatusCode.Should().Be(HttpStatusCode.OK);
        getResponse.Headers.CacheControl!.NoStore.Should().BeTrue();

        var fetched = (await getResponse.Content.ReadFromJsonAsync<ScanResultDto>(JsonOptions))!;
        fetched.Id.Should().Be(accepted.Id);
        fetched.Status.Should().Be(ScanStatus.Pending);
        fetched.Verdict.Should().BeNull();

        // 3) List -> contains the scan
        var listResponse = await SendAsync(client, HttpMethod.Get, "/api/scans?page=1&pageSize=20", auth.AccessToken);
        listResponse.StatusCode.Should().Be(HttpStatusCode.OK);

        var page = (await listResponse.Content.ReadFromJsonAsync<PagedResult<ScanSummaryDto>>(JsonOptions))!;
        page.Total.Should().Be(1);
        page.Items.Should().ContainSingle(x => x.Id == accepted.Id);

        // 4) Cancel -> 200 Cancelled (and excluded from List)
        var cancelResponse = await SendAsync(client, HttpMethod.Post, $"/api/scans/{accepted.Id}/cancel", auth.AccessToken);
        cancelResponse.StatusCode.Should().Be(HttpStatusCode.OK);

        var cancelled = (await cancelResponse.Content.ReadFromJsonAsync<ScanResultDto>(JsonOptions))!;
        cancelled.Status.Should().Be(ScanStatus.Cancelled);

        var listAfterCancel = await SendAsync(client, HttpMethod.Get, "/api/scans", auth.AccessToken);
        var pageAfterCancel = (await listAfterCancel.Content.ReadFromJsonAsync<PagedResult<ScanSummaryDto>>(JsonOptions))!;
        pageAfterCancel.Total.Should().Be(0);

        // 5) Delete -> 204, then Get -> 404
        var deleteResponse = await SendAsync(client, HttpMethod.Delete, $"/api/scans/{accepted.Id}", auth.AccessToken);
        deleteResponse.StatusCode.Should().Be(HttpStatusCode.NoContent);

        var getAfterDelete = await SendAsync(client, HttpMethod.Get, $"/api/scans/{accepted.Id}", auth.AccessToken);
        getAfterDelete.StatusCode.Should().Be(HttpStatusCode.NotFound);
    }

    [Fact]
    public async Task All_scan_endpoints_require_authentication()
    {
        var client = await ClientAsync();
        var id = Guid.NewGuid();

        (await client.PostAsJsonAsync("/api/scans", new CreateScanRequest(InputType.Text, "hi"))).StatusCode
            .Should().Be(HttpStatusCode.Unauthorized);
        (await client.GetAsync($"/api/scans/{id}")).StatusCode
            .Should().Be(HttpStatusCode.Unauthorized);
        (await client.GetAsync("/api/scans")).StatusCode
            .Should().Be(HttpStatusCode.Unauthorized);
        (await client.DeleteAsync($"/api/scans/{id}")).StatusCode
            .Should().Be(HttpStatusCode.Unauthorized);
        (await client.PostAsync($"/api/scans/{id}/cancel", null)).StatusCode
            .Should().Be(HttpStatusCode.Unauthorized);
    }

    [Theory]
    [InlineData(UserRole.Reviewer)]
    [InlineData(UserRole.Admin)]
    public async Task Non_user_roles_are_forbidden_from_scan_endpoints(UserRole role)
    {
        var token = await LoginTokenAsync(role);
        var client = await ClientAsync();

        var create = await SendAsync(client, HttpMethod.Post, "/api/scans", token, new CreateScanRequest(InputType.Text, "hi"));
        var list = await SendAsync(client, HttpMethod.Get, "/api/scans", token);

        create.StatusCode.Should().Be(HttpStatusCode.Forbidden);
        list.StatusCode.Should().Be(HttpStatusCode.Forbidden);
    }

    [Fact]
    public async Task Non_owner_gets_404_on_get_cancel_and_delete()
    {
        var client = await ClientAsync();
        var owner = await RegisterAsync(client);
        var other = await RegisterAsync(client);

        var create = await SendAsync(client, HttpMethod.Post, "/api/scans", owner.AccessToken, new CreateScanRequest(InputType.Text, "private"));
        var scanId = (await create.Content.ReadFromJsonAsync<ScanAcceptedDto>(JsonOptions))!.Id;

        (await SendAsync(client, HttpMethod.Get, $"/api/scans/{scanId}", other.AccessToken)).StatusCode
            .Should().Be(HttpStatusCode.NotFound);
        (await SendAsync(client, HttpMethod.Post, $"/api/scans/{scanId}/cancel", other.AccessToken)).StatusCode
            .Should().Be(HttpStatusCode.NotFound);
        (await SendAsync(client, HttpMethod.Delete, $"/api/scans/{scanId}", other.AccessToken)).StatusCode
            .Should().Be(HttpStatusCode.NotFound);
    }

    [Fact]
    public async Task Validation_errors_are_localized_while_code_stays_constant()
    {
        var client = await ClientAsync();
        var auth = await RegisterAsync(client);
        var invalid = new CreateScanRequest(InputType.Link, "ftp://invalid.example");

        var arResponse = await SendAsync(client, HttpMethod.Post, "/api/scans", auth.AccessToken, invalid, acceptLanguage: "ar");
        var enResponse = await SendAsync(client, HttpMethod.Post, "/api/scans", auth.AccessToken, invalid, acceptLanguage: "en-US");

        arResponse.StatusCode.Should().Be(HttpStatusCode.BadRequest);
        enResponse.StatusCode.Should().Be(HttpStatusCode.BadRequest);

        var arError = await ReadErrorAsync(arResponse);
        var enError = await ReadErrorAsync(enResponse);

        arError.Code.Should().Be(ErrorCodes.ValidationError);
        enError.Code.Should().Be(ErrorCodes.ValidationError);
        arError.Message.Should().NotBe(enError.Message);
        arError.Details!.Single().Message.Should().NotBe(enError.Details!.Single().Message);
    }

    [Fact]
    public async Task Cancel_on_completed_scan_returns_409_conflict()
    {
        var client = await ClientAsync();
        var auth = await RegisterAsync(client);

        var create = await SendAsync(client, HttpMethod.Post, "/api/scans", auth.AccessToken, new CreateScanRequest(InputType.Text, "done"));
        var scanId = (await create.Content.ReadFromJsonAsync<ScanAcceptedDto>(JsonOptions))!.Id;

        var factory = await _fixture.GetSharedApiAsync();
        using (var scope = factory.Services.CreateScope())
        {
            var db = scope.ServiceProvider.GetRequiredService<IAppDbContext>();
            var scan = await db.Scans.SingleAsync(x => x.Id == scanId);
            scan.StartProcessing();
            scan.Complete(DateTime.UtcNow);
            await db.SaveChangesAsync();
        }

        var response = await SendAsync(client, HttpMethod.Post, $"/api/scans/{scanId}/cancel", auth.AccessToken);

        response.StatusCode.Should().Be(HttpStatusCode.Conflict);
        (await ReadErrorAsync(response)).Code.Should().Be(ErrorCodes.Conflict);
    }
}