using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class EvidenceConfiguration : IEntityTypeConfiguration<Evidence>
{
    public void Configure(EntityTypeBuilder<Evidence> builder)
    {
        builder.ToTable("Evidence", table =>
        {
            table.HasCheckConstraint("CK_Evidence_Type", "[Type] IN (N'ThreatFeed', N'FactCheck', N'KnowledgeBase', N'UserReports', N'ModelAnalysis')");
            table.HasCheckConstraint("CK_Evidence_Ordinal", "[Ordinal] >= 0 AND [Ordinal] <= 7");
        });

        builder.HasKey(x => x.Id);
        builder.Property(x => x.Id).ValueGeneratedNever();

        builder.Property(x => x.ScanId).IsRequired();
        builder.Property(x => x.Type).HasConversion<string>().HasMaxLength(20).IsRequired();
        builder.Property(x => x.Title).HasMaxLength(300).IsRequired();
        builder.Property(x => x.Url).HasMaxLength(2048);
        builder.Property(x => x.Ordinal).IsRequired();

        builder.HasIndex(x => new { x.ScanId, x.Ordinal })
            .HasDatabaseName("IX_Evidence_Scan");
    }
}