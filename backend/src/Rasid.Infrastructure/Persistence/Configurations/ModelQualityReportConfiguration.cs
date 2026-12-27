using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class ModelQualityReportConfiguration : IEntityTypeConfiguration<ModelQualityReport>
{
    public void Configure(EntityTypeBuilder<ModelQualityReport> builder)
    {
        builder.ToTable(
            "ModelQualityReports",
            table => table.HasCheckConstraint("CK_ModelQualityReports_TestSetName", "[TestSetName] IN (N'Open', N'Egy')"));

        builder.HasKey(x => x.Id);
        builder.Property(x => x.Id).ValueGeneratedNever();

        builder.Property(x => x.ModelVersion).HasMaxLength(100).IsRequired();
        builder.Property(x => x.TestSetVersion).HasMaxLength(100).IsRequired();
        builder.Property(x => x.TestSetName).HasConversion<string>().HasMaxLength(10).IsRequired();
        builder.Property(x => x.ReportJson).IsRequired();

        // No FK on PublishedBy: deleting a user must not remove published reports.
        builder.Property(x => x.PublishedBy).IsRequired();

        builder.HasIndex(x => new { x.ModelVersion, x.TestSetVersion }).IsUnique();
        builder.HasIndex(x => new { x.TestSetName, x.EvaluatedAt }).IsDescending(false, true);
    }
}
