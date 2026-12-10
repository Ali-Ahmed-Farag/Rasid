using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.EntityFrameworkCore.ChangeTracking;
using Microsoft.EntityFrameworkCore.Storage.ValueConversion;
using Rasid.Domain.ValueObjects;

namespace Rasid.Infrastructure.Persistence.Converters;

internal static class ScanJsonConverters
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
        Converters = { new JsonStringEnumConverter() },
    };

    public static ValueConverter<LocalizedText, string> LocalizedText { get; } = new(
        value => SerializeLocalizedText(value),
        json => DeserializeLocalizedText(json));

    public static ValueComparer<LocalizedText> LocalizedTextComparer { get; } = new(
        (left, right) => Equals(left, right),
        value => value.GetHashCode(),
        value => Domain.ValueObjects.LocalizedText.Create(value.ToDictionary()));

    public static ValueConverter<IReadOnlyList<LocalizedText>, string> LocalizedTextList { get; } = new(
        value => SerializeLocalizedTextList(value),
        json => DeserializeLocalizedTextList(json));

    public static ValueComparer<IReadOnlyList<LocalizedText>> LocalizedTextListComparer { get; } = new(
        (left, right) => left != null && right != null && left.SequenceEqual(right),
        value => value.Aggregate(0, (hash, item) => HashCode.Combine(hash, item.GetHashCode())),
        value => value.Select(item => Domain.ValueObjects.LocalizedText.Create(item.ToDictionary())).ToArray());

    public static ValueConverter<ExtractedData, string> ExtractedData { get; } = new(
        value => SerializeExtractedData(value),
        json => DeserializeExtractedData(json));

    public static ValueComparer<ExtractedData> ExtractedDataComparer { get; } = new(
        (left, right) => AreExtractedEqual(left, right),
        value => ComputeExtractedHash(value),
        value => Domain.ValueObjects.ExtractedData.Create(value.Claims, value.Links, value.Phones, value.Entities));

    public static ValueConverter<AgentStatuses, string> AgentStatuses { get; } = new(
        value => JsonSerializer.Serialize(value, JsonOptions),
        json => DeserializeAgentStatuses(json));

    public static ValueComparer<AgentStatuses> AgentStatusesComparer { get; } = new(
        (left, right) => Equals(left, right),
        value => value.GetHashCode(),
        value => value);

    private static string SerializeLocalizedText(LocalizedText value) =>
        JsonSerializer.Serialize(value.ToDictionary(), JsonOptions);

    private static LocalizedText DeserializeLocalizedText(string json)
    {
        var map = JsonSerializer.Deserialize<Dictionary<string, string>>(json, JsonOptions)
            ?? throw new InvalidOperationException("Stored LocalizedText JSON is null.");

        return Domain.ValueObjects.LocalizedText.Create(map);
    }

    private static string SerializeLocalizedTextList(IReadOnlyList<LocalizedText> values) =>
        JsonSerializer.Serialize(values.Select(v => v.ToDictionary()).ToArray(), JsonOptions);

    private static IReadOnlyList<LocalizedText> DeserializeLocalizedTextList(string json)
    {
        var items = JsonSerializer.Deserialize<List<Dictionary<string, string>>>(json, JsonOptions)
            ?? throw new InvalidOperationException("Stored ReasonsJson is null.");

        return items.Select(Domain.ValueObjects.LocalizedText.Create).ToArray();
    }

    private static string SerializeExtractedData(ExtractedData value) =>
        JsonSerializer.Serialize(
            new ExtractedDataDto(value.Claims, value.Links, value.Phones, value.Entities),
            JsonOptions);

    private static ExtractedData DeserializeExtractedData(string json)
    {
        var dto = JsonSerializer.Deserialize<ExtractedDataDto>(json, JsonOptions)
            ?? throw new InvalidOperationException("Stored ExtractedJson is null.");

        return Domain.ValueObjects.ExtractedData.Create(dto.Claims, dto.Links, dto.Phones, dto.Entities);
    }

    private static AgentStatuses DeserializeAgentStatuses(string json)
    {
        return JsonSerializer.Deserialize<AgentStatuses>(json, JsonOptions)
            ?? throw new InvalidOperationException("Stored AgentsJson is null.");
    }

    private static bool AreExtractedEqual(ExtractedData? left, ExtractedData? right)
    {
        if (ReferenceEquals(left, right))
        {
            return true;
        }

        if (left is null || right is null)
        {
            return false;
        }

        return left.Claims.SequenceEqual(right.Claims, StringComparer.Ordinal)
            && left.Links.SequenceEqual(right.Links, StringComparer.Ordinal)
            && left.Phones.SequenceEqual(right.Phones, StringComparer.Ordinal)
            && left.Entities.SequenceEqual(right.Entities, StringComparer.Ordinal);
    }

    private static int ComputeExtractedHash(ExtractedData value)
    {
        var hash = new HashCode();
        foreach (var item in value.Claims) hash.Add(item, StringComparer.Ordinal);
        foreach (var item in value.Links) hash.Add(item, StringComparer.Ordinal);
        foreach (var item in value.Phones) hash.Add(item, StringComparer.Ordinal);
        foreach (var item in value.Entities) hash.Add(item, StringComparer.Ordinal);
        return hash.ToHashCode();
    }

    private sealed record ExtractedDataDto(
        IReadOnlyList<string>? Claims,
        IReadOnlyList<string>? Links,
        IReadOnlyList<string>? Phones,
        IReadOnlyList<string>? Entities);
}