using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace Countersign.Api.Data.Migrations
{
    /// <inheritdoc />
    public partial class AddMeasurement : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.AddColumn<DateTimeOffset>(
                name: "ExtractionFinishedAt",
                table: "Dictations",
                type: "timestamp with time zone",
                nullable: true);

            migrationBuilder.AddColumn<DateTimeOffset>(
                name: "ExtractionStartedAt",
                table: "Dictations",
                type: "timestamp with time zone",
                nullable: true);

            migrationBuilder.CreateTable(
                name: "ReviewLogs",
                columns: table => new
                {
                    DictationId = table.Column<Guid>(type: "uuid", nullable: false),
                    InterfaceVersion = table.Column<string>(type: "text", nullable: false),
                    ActiveMs = table.Column<long>(type: "bigint", nullable: false),
                    Events = table.Column<string>(type: "jsonb", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_ReviewLogs", x => x.DictationId);
                    table.ForeignKey(
                        name: "FK_ReviewLogs_Dictations_DictationId",
                        column: x => x.DictationId,
                        principalTable: "Dictations",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Cascade);
                });
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropTable(
                name: "ReviewLogs");

            migrationBuilder.DropColumn(
                name: "ExtractionFinishedAt",
                table: "Dictations");

            migrationBuilder.DropColumn(
                name: "ExtractionStartedAt",
                table: "Dictations");
        }
    }
}
