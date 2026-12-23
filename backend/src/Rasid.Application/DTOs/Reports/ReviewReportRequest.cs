using Rasid.Domain.Enums;

namespace Rasid.Application.DTOs.Reports;

/// <summary>Category and Note are ignored when the decision is Reject.</summary>
public sealed record ReviewReportRequest(ReviewAction? Decision, Category? Category, string? Note);
