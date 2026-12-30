using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Rasid.Domain.Entities;

namespace Rasid.Infrastructure.Persistence.Configurations;

public sealed class DeviceConfiguration : IEntityTypeConfiguration<Device>
{
    public void Configure(EntityTypeBuilder<Device> builder)
    {
        builder.ToTable(
            "Devices",
            table => table.HasCheckConstraint("CK_Devices_Platform", "[Platform] IN (N'Android')"));

        builder.HasKey(x => x.Id);
        builder.Property(x => x.Id).ValueGeneratedNever();

        // So a logout or account deletion can't remove a device that just moved to another user.
        builder.Property(x => x.UserId).IsConcurrencyToken();
        builder.HasOne<User>().WithMany().HasForeignKey(x => x.UserId).OnDelete(DeleteBehavior.Cascade);

        builder.Property(x => x.Platform).HasConversion<string>().HasMaxLength(10).IsRequired();

        // Push tokens are case-sensitive, and the database default collation is not.
        builder.Property(x => x.Token)
            .HasMaxLength(Device.MaxTokenLength)
            .UseCollation("Latin1_General_100_BIN2")
            .IsRequired();
        builder.HasIndex(x => x.Token).IsUnique();
    }
}
