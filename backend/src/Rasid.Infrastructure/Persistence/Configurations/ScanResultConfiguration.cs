using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;
using Rasid.Infrastructure.Persistence.Converters;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class ScanResultConfiguration : IEntityTypeConfiguration<ScanResult>
{
    public void Configure(EntityTypeBuilder<ScanResult> builder)
    {
        builder.ToTable("ScanResults", table =>
        {
            table.HasCheckConstraint("CK_ScanResults_Verdict", "[Verdict] IN (N'Safe', N'Suspicious', N'Dangerous', N'Unsure')");
            table.HasCheckConstraint("CK_ScanResults_Category_Enum", "[Category] IS NULL OR [Category] IN (N'Scam', N'Misinformation', N'Normal')");
            table.HasCheckConstraint("CK_ScanResults_Category", "[Category] IS NOT NULL OR [Verdict] = N'Unsure'");
            table.HasCheckConstraint("CK_ScanResults_Confidence", "[Confidence] >= 0 AND [Confidence] <= 1");
        });

        builder.HasKey(x => x.ScanId);
        builder.Property(x => x.ScanId).ValueGeneratedNever();

        builder.Property(x => x.Verdict).HasConversion<string>().HasMaxLength(20).IsRequired();
        builder.Property(x => x.Category).HasConversion<string>().HasMaxLength(20);
        builder.Property(x => x.Confidence).HasPrecision(5, 4).IsRequired();

        builder.Property(x => x.Summary)
            .HasColumnName("SummaryJson")
            .HasConversion(ScanJsonConverters.LocalizedText, ScanJsonConverters.LocalizedTextComparer)
            .IsRequired();

        builder.Property(x => x.Reasons)
            .HasColumnName("ReasonsJson")
            .HasConversion(ScanJsonConverters.LocalizedTextList, ScanJsonConverters.LocalizedTextListComparer)
            .IsRequired();

        builder.Property(x => x.Extracted)
            .HasColumnName("ExtractedJson")
            .HasConversion(ScanJsonConverters.ExtractedData, ScanJsonConverters.ExtractedDataComparer)
            .IsRequired();

        builder.Property(x => x.Agents)
            .HasColumnName("AgentsJson")
            .HasConversion(ScanJsonConverters.AgentStatuses, ScanJsonConverters.AgentStatusesComparer)
            .IsRequired();

        builder.Property(x => x.OcrText);
    }
}