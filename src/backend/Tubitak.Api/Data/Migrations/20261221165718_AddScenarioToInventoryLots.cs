using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace Tubitak.Api.Data.Migrations
{
    /// <inheritdoc />
    public partial class AddScenarioToInventoryLots : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropIndex(
                name: "IX_InventoryLots_MedicineId_LotId",
                table: "InventoryLots");

            migrationBuilder.AddColumn<string>(
                name: "ScenarioId",
                table: "InventoryLots",
                type: "TEXT",
                maxLength: 10,
                nullable: false,
                defaultValue: "");

            migrationBuilder.CreateIndex(
                name: "IX_InventoryLots_MedicineId_ScenarioId_LotId",
                table: "InventoryLots",
                columns: new[] { "MedicineId", "ScenarioId", "LotId" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_InventoryLots_ScenarioId",
                table: "InventoryLots",
                column: "ScenarioId");

            migrationBuilder.AddForeignKey(
                name: "FK_InventoryLots_Scenarios_ScenarioId",
                table: "InventoryLots",
                column: "ScenarioId",
                principalTable: "Scenarios",
                principalColumn: "Id",
                onDelete: ReferentialAction.Restrict);
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropForeignKey(
                name: "FK_InventoryLots_Scenarios_ScenarioId",
                table: "InventoryLots");

            migrationBuilder.DropIndex(
                name: "IX_InventoryLots_MedicineId_ScenarioId_LotId",
                table: "InventoryLots");

            migrationBuilder.DropIndex(
                name: "IX_InventoryLots_ScenarioId",
                table: "InventoryLots");

            migrationBuilder.DropColumn(
                name: "ScenarioId",
                table: "InventoryLots");

            migrationBuilder.CreateIndex(
                name: "IX_InventoryLots_MedicineId_LotId",
                table: "InventoryLots",
                columns: new[] { "MedicineId", "LotId" },
                unique: true);
        }
    }
}
