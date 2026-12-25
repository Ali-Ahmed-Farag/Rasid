using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class TrendDailyDomainCountConfiguration : IEntityTypeConfiguration<TrendDailyDomainCount>
{
    public void Configure(EntityTypeBuilder<TrendDailyDomainCount> builder)
    {
        builder.ToTable("TrendDailyDomainCounts", table =>
            table.HasCheckConstraint("CK_TrendDom_Count", "[Count] > 0"));

        builder.HasKey(x => x.Id);

        builder.Property(x => x.Day).IsRequired();
        builder.Property(x => x.Domain).HasMaxLength(ScanTrendFact.MaxDomainLength).IsUnicode(false).IsRequired();
        builder.Property(x => x.Count).IsRequired();

        builder.HasIndex(x => new { x.Day, x.Domain })
            .HasDatabaseName("UX_TrendDom_Day")
            .IsUnique();
    }
}
