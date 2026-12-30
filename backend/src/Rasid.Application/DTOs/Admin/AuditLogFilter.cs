namespace Rasid.Application.DTOs.Admin;

/// <summary>Optional filters. The dates are UTC days, both included (D54).</summary>
public sealed record AuditLogFilter(string? Action, DateOnly? From, DateOnly? To);
