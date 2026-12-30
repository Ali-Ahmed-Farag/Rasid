using FirebaseAdmin.Messaging;
using Rasid.Infrastructure.Push;

namespace Rasid.Infrastructure.Tests;

public sealed class FcmInvalidTokensTests
{
    [Fact]
    public void Only_dead_tokens_are_reported()
    {
        string[] tokens = ["ok", "gone", "bad", "busy"];
        MessagingErrorCode?[] errors =
            [null, MessagingErrorCode.Unregistered, MessagingErrorCode.InvalidArgument, MessagingErrorCode.Unavailable];

        FcmPushSender.InvalidTokens(tokens, errors).Should().Equal("gone", "bad");
    }

    [Fact]
    public void A_rejected_message_does_not_remove_every_device()
    {
        MessagingErrorCode?[] errors = [MessagingErrorCode.InvalidArgument, MessagingErrorCode.InvalidArgument];

        FcmPushSender.InvalidTokens(["a", "b"], errors).Should().BeEmpty();
    }
}
