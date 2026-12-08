using Microsoft.OpenApi.Any;
using Microsoft.OpenApi.Models;
using Swashbuckle.AspNetCore.SwaggerGen;

namespace Rasid.Api.Swagger;

/// <summary>بيوثّق هيدر Accept-Language (اختياري) على كل endpoint. وصفي بس: مفيش تغيير في شكل أي رد.</summary>
public sealed class AcceptLanguageOperationFilter : IOperationFilter
{
    private const string HeaderName = "Accept-Language";

    public void Apply(OpenApiOperation operation, OperationFilterContext context)
    {
        operation.Parameters ??= new List<OpenApiParameter>();

        if (operation.Parameters.Any(p =>
                p.In == ParameterLocation.Header
                && string.Equals(p.Name, HeaderName, StringComparison.OrdinalIgnoreCase)))
        {
            return;
        }

        operation.Parameters.Add(new OpenApiParameter
        {
            Name = HeaderName,
            In = ParameterLocation.Header,
            Required = false,
            Description = "لغة الرسائل: ar (الافتراضي) أو en. أي لغة تانية ترجع للعربي. "
                + "الـ code ثابت دايمًا، والـ message هو اللي بيتترجم.",
            Schema = new OpenApiSchema
            {
                Type = "string",
                Default = new OpenApiString("ar"),
                Example = new OpenApiString("en"),
            },
        });
    }
}