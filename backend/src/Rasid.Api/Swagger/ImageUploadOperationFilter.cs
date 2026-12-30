using Microsoft.OpenApi.Any;
using Microsoft.OpenApi.Models;
using Rasid.Api.Uploads;
using Swashbuckle.AspNetCore.SwaggerGen;

namespace Rasid.Api.Swagger;

/// <summary>Marks the action whose multipart body is read manually, so Swagger can document it.</summary>
[AttributeUsage(AttributeTargets.Method)]
public sealed class ImageUploadAttribute : Attribute;

/// <summary>Documents the multipart request and the 202 example of POST /api/scans/image.</summary>
public sealed class ImageUploadOperationFilter : IOperationFilter
{
    public void Apply(OpenApiOperation operation, OperationFilterContext context)
    {
        if (!context.ApiDescription.ActionDescriptor.EndpointMetadata.OfType<ImageUploadAttribute>().Any())
        {
            return;
        }

        operation.RequestBody = new OpenApiRequestBody
        {
            Required = true,
            Description = "صورة واحدة JPEG أو PNG أو WebP، و4096 بكسل للضلع كحد أقصى. حد الحجم حسب إعداد السيرفر (4 MiB على الاستضافة الحالية، و10 MiB افتراضيًا).",
            Content =
            {
                ["multipart/form-data"] = new OpenApiMediaType
                {
                    Schema = new OpenApiSchema
                    {
                        Type = "object",
                        Required = new HashSet<string> { ImageUploadForm.FieldName },
                        Properties =
                        {
                            [ImageUploadForm.FieldName] = new OpenApiSchema { Type = "string", Format = "binary" },
                        },
                    },
                },
            },
        };

        if (operation.Responses.TryGetValue("202", out var accepted)
            && accepted.Content.TryGetValue("application/json", out var json))
        {
            json.Example = new OpenApiObject
            {
                ["id"] = new OpenApiString("3b1c2f7e-5a0e-4a53-9a77-0f3a1f0b6c11"),
                ["status"] = new OpenApiString("Pending"),
                ["inputType"] = new OpenApiString("Image"),
                ["createdAt"] = new OpenApiString("2026-11-04T10:00:00Z"),
            };
        }
    }
}
