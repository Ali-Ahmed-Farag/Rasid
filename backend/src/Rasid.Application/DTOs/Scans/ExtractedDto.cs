namespace Rasid.Application.DTOs.Scans;

public sealed record ExtractedDto(
    IReadOnlyList<string> Claims,
    IReadOnlyList<string> Links,
    IReadOnlyList<string> Phones,
    IReadOnlyList<string> Entities)
{
    public static readonly ExtractedDto Empty = new([], [], [], []);
}