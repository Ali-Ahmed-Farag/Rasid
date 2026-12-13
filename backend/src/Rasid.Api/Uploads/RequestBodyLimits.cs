namespace Rasid.Api.Uploads;

/// <summary>Request body limits (Spec 468): 64 KiB for every endpoint, 11 MiB for the image upload.</summary>
public static class RequestBodyLimits
{
    public const long DefaultBytes = 64 * 1024;

    public const long ImageBytes = 11 * 1024 * 1024;
}
