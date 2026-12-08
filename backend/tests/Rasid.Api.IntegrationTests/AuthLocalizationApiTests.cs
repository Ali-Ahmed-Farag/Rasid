using System.Globalization;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text;
using Rasid.Api.IntegrationTests.Fixtures;
using Rasid.Application.Common;
using Rasid.Application.DTOs.Auth;
using Rasid.Application.Localization;

namespace Rasid.Api.IntegrationTests;

/// <summary>
/// اللغة من Accept-Language على مسار الـ Auth الكامل (D1/D2): الـ code والـ details[].field ثابتين،
/// والـ message بس هو اللي بيتغير. على SQL Server حقيقي.
/// </summary>
[Collection(SqlServerCollection.Name)]
public class AuthLocalizationApiTests
{
    private const string Password = "Passw0rdX";

    private readonly SqlServerFixture _fixture;

    public AuthLocalizationApiTests(SqlServerFixture fixture)
    {
        _fixture = fixture;
    }

    // ================= helpers =================

    private static string UniqueEmail() => $"{Guid.NewGuid():N}@example.com";

    private async Task<HttpClient> ClientAsync() => (await _fixture.GetSharedApiAsync()).CreateClient();

    private static async Task<HttpResponseMessage> SendAsync(
        HttpClient client,
        HttpMethod method,
        string url,
        string? language,
        HttpContent? content = null,
        string? token = null)
    {
        var request = new HttpRequestMessage(method, url) { Content = content };

        if (language is not null)
        {
            request.Headers.TryAddWithoutValidation("Accept-Language", language);
        }

        if (token is not null)
        {
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
        }

        return await client.SendAsync(request);
    }

    private static Task<HttpResponseMessage> PostJsonAsync(HttpClient client, string url, string? language, object body) =>
        SendAsync(client, HttpMethod.Post, url, language, JsonContent.Create(body));

    private static async Task<ApiError> ReadErrorAsync(HttpResponseMessage response) =>
        (await response.Content.ReadFromJsonAsync<ApiError>())!;

    private static string Expected(string key, string language) => Messages.Get(key, new CultureInfo(language));

    private static async Task<string> RegisterAndGetEmailAsync(HttpClient client)
    {
        var email = UniqueEmail();
        var response = await PostJsonAsync(client, "/api/auth/register", "ar", new RegisterRequest(email, Password, "Ali"));

        response.StatusCode.Should().Be(HttpStatusCode.Created);

        return email;
    }

    // ================= المسارات =================

    [Theory]
    [InlineData("ar")]
    [InlineData("en")]
    public async Task Duplicate_email_returns_409_with_the_message_in_the_requested_language(string language)
    {
        var client = await ClientAsync();
        var email = await RegisterAndGetEmailAsync(client);

        var response = await PostJsonAsync(client, "/api/auth/register", language, new RegisterRequest(email, Password, "Ali"));
        var error = await ReadErrorAsync(response);

        response.StatusCode.Should().Be(HttpStatusCode.Conflict);
        error.Code.Should().Be(ErrorCodes.Conflict);
        error.Message.Should().Be(Expected(MessageKeys.Auth.EmailTaken, language));
        error.TraceId.Should().NotBeNullOrWhiteSpace();
    }

    [Theory]
    [InlineData("ar")]
    [InlineData("en")]
    public async Task Wrong_password_and_unknown_email_return_the_same_localized_401(string language)
    {
        var client = await ClientAsync();
        var email = await RegisterAndGetEmailAsync(client);

        var wrongPassword = await PostJsonAsync(client, "/api/auth/login", language, new LoginRequest(email, "WrongPassw0rd"));
        var unknownEmail = await PostJsonAsync(client, "/api/auth/login", language, new LoginRequest(UniqueEmail(), Password));

        wrongPassword.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        unknownEmail.StatusCode.Should().Be(HttpStatusCode.Unauthorized);

        var first = await ReadErrorAsync(wrongPassword);
        var second = await ReadErrorAsync(unknownEmail);

        first.Code.Should().Be(ErrorCodes.Unauthorized).And.Be(second.Code);
        first.Message.Should().Be(Expected(MessageKeys.Auth.InvalidCredentials, language)).And.Be(second.Message);
    }

    [Fact]
    public async Task Validation_errors_keep_code_and_fields_and_only_the_messages_change()
    {
        var client = await ClientAsync();
        var body = new RegisterRequest("bad", "short", "A");

        var arabic = await ReadErrorAsync(await PostJsonAsync(client, "/api/auth/register", "ar", body));
        var english = await ReadErrorAsync(await PostJsonAsync(client, "/api/auth/register", "en", body));

        arabic.Code.Should().Be(ErrorCodes.ValidationError).And.Be(english.Code);

        arabic.Details.Should().NotBeNullOrEmpty();
        english.Details!.Select(d => d.Field).Should().Equal(arabic.Details!.Select(d => d.Field));
        english.Details!.Select(d => d.Field).Should().BeEquivalentTo(new[] { "email", "password", "displayName" });

        arabic.Message.Should().Be(Expected(ErrorCodes.ValidationError, "ar"));
        english.Message.Should().Be(Expected(ErrorCodes.ValidationError, "en"));

        for (var i = 0; i < arabic.Details!.Count; i++)
        {
            english.Details![i].Message.Should().NotBe(arabic.Details[i].Message, "field {0}", arabic.Details[i].Field);
        }

        english.Details!.Single(d => d.Field == "password").Message
            .Should().Be("Password must be at least 8 characters.");
    }

    [Theory]
    [InlineData("ar")]
    [InlineData("en")]
    public async Task Malformed_json_returns_a_localized_400_without_internal_details(string language)
    {
        var client = await ClientAsync();

        var response = await SendAsync(
            client,
            HttpMethod.Post,
            "/api/auth/login",
            language,
            new StringContent("{ not json", Encoding.UTF8, "application/json"));

        var error = await ReadErrorAsync(response);

        response.StatusCode.Should().Be(HttpStatusCode.BadRequest);
        error.Code.Should().Be(ErrorCodes.ValidationError);
        error.Message.Should().Be(Expected(ErrorCodes.ValidationError, language));
        error.Details.Should().NotBeNullOrEmpty();
        error.Details!.Should().OnlyContain(d => d.Message == Expected(MessageKeys.Validation.InvalidValue, language));
    }

    [Theory]
    [InlineData("ar")]
    [InlineData("en")]
    public async Task Missing_token_returns_a_localized_401(string language)
    {
        var client = await ClientAsync();

        var response = await SendAsync(client, HttpMethod.Get, "/api/auth/me", language);
        var error = await ReadErrorAsync(response);

        response.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        response.Headers.WwwAuthenticate.Should().ContainSingle().Which.Scheme.Should().Be("Bearer");
        error.Code.Should().Be(ErrorCodes.Unauthorized);
        error.Message.Should().Be(Expected(ErrorCodes.Unauthorized, language));
    }

    [Theory]
    [InlineData("ar")]
    [InlineData("en")]
    public async Task Insufficient_role_returns_a_localized_403(string language)
    {
        var client = await ClientAsync();
        var registered = await PostJsonAsync(
            client,
            "/api/auth/register",
            "ar",
            new RegisterRequest(UniqueEmail(), Password, "Ali"));
        var auth = (await registered.Content.ReadFromJsonAsync<AuthResponse>())!;

        // User العادي على endpoint للـ Admin (probe من مشروع الاختبارات).
        var response = await SendAsync(client, HttpMethod.Get, "/test/policy/admin", language, token: auth.AccessToken);
        var error = await ReadErrorAsync(response);

        response.StatusCode.Should().Be(HttpStatusCode.Forbidden);
        error.Code.Should().Be(ErrorCodes.Forbidden);
        error.Message.Should().Be(Expected(ErrorCodes.Forbidden, language));
    }

    [Theory]
    [InlineData("ar")]
    [InlineData("en")]
    public async Task Unknown_refresh_token_returns_a_localized_401(string language)
    {
        var client = await ClientAsync();

        var response = await PostJsonAsync(client, "/api/auth/refresh", language, new RefreshRequest("unknown-token"));
        var error = await ReadErrorAsync(response);

        response.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
        error.Code.Should().Be(ErrorCodes.Unauthorized);
        error.Message.Should().Be(Expected(MessageKeys.Auth.SessionExpired, language));
    }

    // ================= الهيدرز واللغة الافتراضية =================

    [Theory]
    [InlineData(null, "ar")]
    [InlineData("fr", "ar")]
    [InlineData("en-US", "en")]
    [InlineData("ar", "ar")]
    public async Task Every_response_carries_Content_Language_and_Vary(string? header, string expected)
    {
        var client = await ClientAsync();

        var response = await SendAsync(client, HttpMethod.Get, "/api/auth/me", header);

        response.Content.Headers.ContentLanguage.Should().ContainSingle().Which.Should().Be(expected);
        response.Headers.Vary.Should().Contain("Accept-Language");
    }

    [Fact]
    public async Task Missing_or_unsupported_language_defaults_to_arabic_in_the_body()
    {
        var client = await ClientAsync();
        var email = await RegisterAndGetEmailAsync(client);

        foreach (var header in new string?[] { null, "fr", "de-DE,de;q=0.9" })
        {
            var response = await PostJsonAsync(client, "/api/auth/register", header, new RegisterRequest(email, Password, "Ali"));
            var error = await ReadErrorAsync(response);

            error.Message.Should().Be(Expected(MessageKeys.Auth.EmailTaken, "ar"), "header: {0}", header ?? "(none)");
        }
    }

    [Fact]
    public async Task Successful_responses_are_not_affected_by_the_language()
    {
        var client = await ClientAsync();
        var email = await RegisterAndGetEmailAsync(client);

        var arabic = await PostJsonAsync(client, "/api/auth/login", "ar", new LoginRequest(email, Password));
        var english = await PostJsonAsync(client, "/api/auth/login", "en", new LoginRequest(email, Password));

        arabic.StatusCode.Should().Be(HttpStatusCode.OK);
        english.StatusCode.Should().Be(HttpStatusCode.OK);

        var arabicBody = (await arabic.Content.ReadFromJsonAsync<AuthResponse>())!;
        var englishBody = (await english.Content.ReadFromJsonAsync<AuthResponse>())!;

        englishBody.User.Should().Be(arabicBody.User);
        englishBody.ExpiresInSeconds.Should().Be(arabicBody.ExpiresInSeconds);
    }
}