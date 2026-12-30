using System.Text.Json;

namespace Rasid.Application.Interfaces;

public interface IModelQualityService
{
    /// <summary>Validates and stores a report. Returns it as it was sent.</summary>
    Task<JsonElement> PublishAsync(JsonElement report, CancellationToken cancellationToken = default);

    /// <summary>Latest egy report, else latest open one, unless a test set is asked for.</summary>
    Task<JsonElement> GetCurrentAsync(string? testSet, CancellationToken cancellationToken = default);
}
