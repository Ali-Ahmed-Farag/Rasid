using FirebaseAdmin;
using FirebaseAdmin.Messaging;
using Google.Apis.Auth.OAuth2;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging;
using Rasid.Application.Interfaces;

namespace Rasid.Infrastructure.Push;

/// <summary>Firebase Cloud Messaging. Never logs tokens or the credentials path.</summary>
public sealed class FcmPushSender : IPushSender
{
    private readonly FirebaseMessaging? _messaging;

    public FcmPushSender(IConfiguration configuration, ILogger<FcmPushSender> logger)
    {
        var projectId = configuration["RASID_FCM_PROJECT_ID"];
        var credentialsPath = configuration["RASID_FCM_CREDENTIALS_PATH"];

        if (string.IsNullOrWhiteSpace(projectId) || string.IsNullOrWhiteSpace(credentialsPath))
        {
            logger.LogWarning("Push is disabled: Firebase is not configured. {errorCode}", "push_not_configured");
            return;
        }

        try
        {
            var credential = CredentialFactory.FromFile(
                credentialsPath, JsonCredentialParameters.ServiceAccountCredentialType);

            // A unique name, because FirebaseApp instances are process-wide.
            var app = FirebaseApp.Create(
                new AppOptions { Credential = credential, ProjectId = projectId },
                $"rasid-{Guid.NewGuid():N}");

            _messaging = FirebaseMessaging.GetMessaging(app);
        }
        catch (Exception)
        {
            // The message could contain the path or part of the key, so it is not logged (D48).
            logger.LogWarning("Push is disabled: the Firebase credentials can't be read. {errorCode}", "push_bad_credentials");
        }
    }

    public bool IsEnabled => _messaging is not null;

    public async Task<PushResult> SendAlertAsync(
        Guid alertId,
        string title,
        IReadOnlyList<string> tokens,
        CancellationToken cancellationToken = default)
    {
        var messaging = _messaging ?? throw new InvalidOperationException("Push is disabled.");

        var response = await messaging.SendEachForMulticastAsync(
            new MulticastMessage
            {
                Tokens = tokens.ToList(),
                Notification = new Notification { Title = title },
                Data = new Dictionary<string, string> { ["type"] = "alert", ["alertId"] = alertId.ToString() },
            },
            cancellationToken);

        var errors = response.Responses
            .Select(r => r.IsSuccess ? null : r.Exception?.MessagingErrorCode)
            .ToList();

        return new PushResult(response.SuccessCount, response.FailureCount, InvalidTokens(tokens, errors));
    }

    /// <summary>Errors are in the same order as the tokens.</summary>
    public static IReadOnlyList<string> InvalidTokens(
        IReadOnlyList<string> tokens,
        IReadOnlyList<MessagingErrorCode?> errors)
    {
        // Every token "invalid" at once means the message is wrong, not the devices.
        var badMessage = errors.Count > 1 && errors.All(e => e == MessagingErrorCode.InvalidArgument);

        return tokens
            .Where((_, i) => errors[i] == MessagingErrorCode.Unregistered
                || (errors[i] == MessagingErrorCode.InvalidArgument && !badMessage))
            .ToList();
    }
}
