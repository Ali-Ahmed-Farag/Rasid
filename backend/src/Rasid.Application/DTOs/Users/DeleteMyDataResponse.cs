namespace Rasid.Application.DTOs.Users;

public sealed record DeleteMyDataResponse(bool Deleted, DeletedCountsDto DeletedCounts);

public sealed record DeletedCountsDto(int Scans, int Reports, int Devices, int Sessions);
