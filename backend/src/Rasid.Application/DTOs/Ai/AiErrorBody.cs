using System.Text.Json;

namespace Rasid.Application.DTOs.Ai;

/// <summary>جسم الخطأ من rasid-ai (نفس الجسم العام: code وmessage وdetails? وtraceId?).</summary>
public sealed record AiErrorBody(string? Code, string? Message, JsonElement? Details, string? TraceId);