using System.Reflection;

namespace Rasid.Application.Common;

/// <summary>أسماء أحداث الـ AuditLogs (قسم 12.3 في الـ Spec). العمود nvarchar(50).</summary>
public static class AuditActions
{
    public const string RoleChange = "role.change";
    public const string ReportReview = "report.review";
    public const string AlertCreate = "alert.create";
    public const string AlertDelete = "alert.delete";
    public const string QualityPublish = "quality.publish";
    public const string UserDeleteData = "user.delete_data";
    public const string AuthRefreshReuse = "auth.refresh_reuse";
    public const string ServiceKeyFailed = "service.key_failed";

    public static IReadOnlyList<string> All { get; } = typeof(AuditActions)
        .GetFields(BindingFlags.Public | BindingFlags.Static)
        .Where(f => f.IsLiteral && f.FieldType == typeof(string))
        .Select(f => (string)f.GetRawConstantValue()!)
        .ToArray();
}
