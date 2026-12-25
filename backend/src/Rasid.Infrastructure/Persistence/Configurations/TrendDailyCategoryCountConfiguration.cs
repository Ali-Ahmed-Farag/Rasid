using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class TrendDailyCategoryCountConfiguration : IEntityTypeConfiguration<TrendDailyCategoryCount>
{
    public void Configure(EntityTypeBuilder<TrendDailyCategoryCount> builder)
    {
        builder.ToTable("TrendDailyCategoryCounts", table =>
        {
            table.HasCheckConstraint("CK_TrendCat", "[Category] IS NULL OR [Category] IN (N'Scam', N'Misinformation', N'Normal')");
            table.HasCheckConstraint("CK_TrendCat_Count", "[Count] >= 0");
        });

        builder.HasKey(x => x.Id);

        builder.Property(x => x.Day).IsRequired();
        builder.Property(x => x.Category).HasConversion<string>().HasMaxLength(20);
        builder.Property(x => x.Count).IsRequired();

        // No filter: EF would exclude NULL, and there must be one unclassified row per day (BD-56).
        builder.HasIndex(x => new { x.Day, x.Category })
            .HasDatabaseName("UX_TrendCat_Day")
            .IsUnique()
            .HasFilter(null);
    }
}
