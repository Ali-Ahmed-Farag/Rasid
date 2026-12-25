using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace Rasid.Infrastructure.Persistence.Migrations
{
    /// <inheritdoc />
    public partial class AddTrendTables : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.CreateTable(
                name: "ScanTrendFacts",
                columns: table => new
                {
                    Id = table.Column<long>(type: "bigint", nullable: false)
                        .Annotation("SqlServer:Identity", "1, 1"),
                    Day = table.Column<DateOnly>(type: "date", nullable: false),
                    Category = table.Column<string>(type: "nvarchar(20)", maxLength: 20, nullable: true),
                    Verdict = table.Column<string>(type: "nvarchar(20)", maxLength: 20, nullable: false),
                    Domain = table.Column<string>(type: "varchar(253)", unicode: false, maxLength: 253, nullable: true)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_ScanTrendFacts", x => x.Id);
                });

            migrationBuilder.CreateTable(
                name: "TrendDailyCategoryCounts",
                columns: table => new
                {
                    Id = table.Column<long>(type: "bigint", nullable: false)
                        .Annotation("SqlServer:Identity", "1, 1"),
                    Day = table.Column<DateOnly>(type: "date", nullable: false),
                    Category = table.Column<string>(type: "nvarchar(20)", maxLength: 20, nullable: true),
                    Count = table.Column<int>(type: "int", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_TrendDailyCategoryCounts", x => x.Id);
                    table.CheckConstraint("CK_TrendCat", "[Category] IS NULL OR [Category] IN (N'Scam', N'Misinformation', N'Normal')");
                    table.CheckConstraint("CK_TrendCat_Count", "[Count] >= 0");
                });

            migrationBuilder.CreateTable(
                name: "TrendDailyDomainCounts",
                columns: table => new
                {
                    Id = table.Column<long>(type: "bigint", nullable: false)
                        .Annotation("SqlServer:Identity", "1, 1"),
                    Day = table.Column<DateOnly>(type: "date", nullable: false),
                    Domain = table.Column<string>(type: "varchar(253)", unicode: false, maxLength: 253, nullable: false),
                    Count = table.Column<int>(type: "int", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_TrendDailyDomainCounts", x => x.Id);
                    table.CheckConstraint("CK_TrendDom_Count", "[Count] > 0");
                });

            migrationBuilder.CreateTable(
                name: "TrendIngestionLedger",
                columns: table => new
                {
                    Id = table.Column<long>(type: "bigint", nullable: false)
                        .Annotation("SqlServer:Identity", "1, 1"),
                    KeyVersion = table.Column<string>(type: "nvarchar(10)", maxLength: 10, nullable: false),
                    DedupKey = table.Column<string>(type: "char(64)", unicode: false, fixedLength: true, maxLength: 64, nullable: false),
                    CommittedAt = table.Column<DateTime>(type: "datetime2", nullable: false, defaultValueSql: "SYSUTCDATETIME()")
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_TrendIngestionLedger", x => x.Id);
                });

            migrationBuilder.CreateIndex(
                name: "IX_ScanTrendFacts_Day",
                table: "ScanTrendFacts",
                column: "Day")
                .Annotation("SqlServer:Include", new[] { "Category", "Verdict", "Domain" });

            migrationBuilder.CreateIndex(
                name: "UX_TrendCat_Day",
                table: "TrendDailyCategoryCounts",
                columns: new[] { "Day", "Category" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "UX_TrendDom_Day",
                table: "TrendDailyDomainCounts",
                columns: new[] { "Day", "Domain" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "UQ_TrendLedger",
                table: "TrendIngestionLedger",
                columns: new[] { "KeyVersion", "DedupKey" },
                unique: true);
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropTable(
                name: "ScanTrendFacts");

            migrationBuilder.DropTable(
                name: "TrendDailyCategoryCounts");

            migrationBuilder.DropTable(
                name: "TrendDailyDomainCounts");

            migrationBuilder.DropTable(
                name: "TrendIngestionLedger");
        }
    }
}
