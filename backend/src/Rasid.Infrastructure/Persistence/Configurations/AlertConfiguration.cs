using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class AlertConfiguration : IEntityTypeConfiguration<Alert>
{
    public void Configure(EntityTypeBuilder<Alert> builder)
    {
        builder.ToTable(
            "Alerts",
            table => table.HasCheckConstraint("CK_Alerts_Dates", "[EndsAt] IS NULL OR [EndsAt] >= [StartsAt]"));

        builder.HasKey(x => x.Id);
        builder.Property(x => x.Id).ValueGeneratedNever();

        builder.Property(x => x.Title).HasMaxLength(Alert.MaxTitleLength).IsRequired();
        builder.Property(x => x.Description).HasMaxLength(Alert.MaxDescriptionLength).IsRequired();

        // No FK on CreatedBy: deleting a user must not remove alerts.
        builder.Property(x => x.CreatedBy).IsRequired();

        // So two deletions at the same time can't both succeed and be audited twice.
        builder.Property(x => x.DeletedAt).IsConcurrencyToken();

        // So two publisher runs can't send the same alert twice.
        builder.Property(x => x.PushSentAt).IsConcurrencyToken();

        builder.HasQueryFilter(x => x.DeletedAt == null);
        builder.HasIndex(x => x.StartsAt).IsDescending();
    }
}
