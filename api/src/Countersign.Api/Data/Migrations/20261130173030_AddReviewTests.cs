using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace Countersign.Api.Data.Migrations
{
    /// <inheritdoc />
    public partial class AddReviewTests : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.AddColumn<string>(
                name: "Solution",
                table: "Suggestions",
                type: "jsonb",
                nullable: true);

            migrationBuilder.AddColumn<string>(
                name: "CaseId",
                table: "Dictations",
                type: "text",
                nullable: true);

            migrationBuilder.AddColumn<Guid>(
                name: "ReviewTestId",
                table: "Dictations",
                type: "uuid",
                nullable: true);

            migrationBuilder.CreateTable(
                name: "ReviewTests",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uuid", nullable: false),
                    Name = table.Column<string>(type: "text", nullable: false),
                    Practice = table.Column<bool>(type: "boolean", nullable: false),
                    CreatedAt = table.Column<DateTimeOffset>(type: "timestamp with time zone", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_ReviewTests", x => x.Id);
                });

            migrationBuilder.CreateIndex(
                name: "IX_Dictations_ReviewTestId",
                table: "Dictations",
                column: "ReviewTestId");

            migrationBuilder.CreateIndex(
                name: "IX_ReviewTests_Name",
                table: "ReviewTests",
                column: "Name",
                unique: true,
                filter: "NOT \"Practice\"");

            migrationBuilder.AddForeignKey(
                name: "FK_Dictations_ReviewTests_ReviewTestId",
                table: "Dictations",
                column: "ReviewTestId",
                principalTable: "ReviewTests",
                principalColumn: "Id");
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropForeignKey(
                name: "FK_Dictations_ReviewTests_ReviewTestId",
                table: "Dictations");

            migrationBuilder.DropTable(
                name: "ReviewTests");

            migrationBuilder.DropIndex(
                name: "IX_Dictations_ReviewTestId",
                table: "Dictations");

            migrationBuilder.DropColumn(
                name: "Solution",
                table: "Suggestions");

            migrationBuilder.DropColumn(
                name: "CaseId",
                table: "Dictations");

            migrationBuilder.DropColumn(
                name: "ReviewTestId",
                table: "Dictations");
        }
    }
}
