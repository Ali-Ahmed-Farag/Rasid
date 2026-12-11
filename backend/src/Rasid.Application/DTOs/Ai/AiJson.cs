using System.Text.Json;

namespace Rasid.Application.DTOs.Ai;

/// <summary>إعدادات الـ JSON لعقد rasid-ai: camelCase وقراءة متسامحة مع حالة الحروف في أسماء الحقول بس.</summary>
public static class AiJson
{
    public static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Web);
}