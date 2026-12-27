using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

#pragma warning disable CA1814 // Prefer jagged arrays over multidimensional

namespace Tubitak.Api.Data.Migrations
{
    /// <inheritdoc />
    public partial class InitialCreate : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.CreateTable(
                name: "Medicines",
                columns: table => new
                {
                    Id = table.Column<int>(type: "INTEGER", nullable: false)
                        .Annotation("Sqlite:Autoincrement", true),
                    SkuId = table.Column<string>(type: "TEXT", maxLength: 50, nullable: false),
                    Name = table.Column<string>(type: "TEXT", maxLength: 200, nullable: false),
                    DemandProfile = table.Column<string>(type: "TEXT", maxLength: 50, nullable: false),
                    MeanDailyDemand = table.Column<double>(type: "REAL", nullable: false),
                    K = table.Column<double>(type: "REAL", nullable: false),
                    SeasonalityAmplitude = table.Column<double>(type: "REAL", nullable: false),
                    NominalLeadTime = table.Column<int>(type: "INTEGER", nullable: false),
                    ShelfLifeClass = table.Column<string>(type: "TEXT", maxLength: 50, nullable: false),
                    ShelfLifeDays = table.Column<int>(type: "INTEGER", nullable: false),
                    CostClass = table.Column<string>(type: "TEXT", maxLength: 50, nullable: false),
                    UnitPurchaseCost = table.Column<double>(type: "REAL", nullable: false),
                    AnnualHoldingRate = table.Column<double>(type: "REAL", nullable: false),
                    FixedOrderCost = table.Column<double>(type: "REAL", nullable: false),
                    DisposalRate = table.Column<double>(type: "REAL", nullable: false),
                    Criticality = table.Column<string>(type: "TEXT", maxLength: 50, nullable: false),
                    StockoutPenaltyMultiplier = table.Column<double>(type: "REAL", nullable: false),
                    MinStockDays = table.Column<int>(type: "INTEGER", nullable: false),
                    IsReferenceProduct = table.Column<bool>(type: "INTEGER", nullable: false),
                    CreatedAtUtc = table.Column<DateTime>(type: "TEXT", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_Medicines", x => x.Id);
                });

            migrationBuilder.CreateTable(
                name: "Scenarios",
                columns: table => new
                {
                    Id = table.Column<string>(type: "TEXT", maxLength: 10, nullable: false),
                    Name = table.Column<string>(type: "TEXT", maxLength: 100, nullable: false),
                    Description = table.Column<string>(type: "TEXT", maxLength: 500, nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_Scenarios", x => x.Id);
                });

            migrationBuilder.CreateTable(
                name: "InventoryLots",
                columns: table => new
                {
                    Id = table.Column<int>(type: "INTEGER", nullable: false)
                        .Annotation("Sqlite:Autoincrement", true),
                    MedicineId = table.Column<int>(type: "INTEGER", nullable: false),
                    LotId = table.Column<string>(type: "TEXT", maxLength: 100, nullable: false),
                    Quantity = table.Column<int>(type: "INTEGER", nullable: false),
                    ArrivalDate = table.Column<DateOnly>(type: "TEXT", nullable: false),
                    ExpiryDate = table.Column<DateOnly>(type: "TEXT", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_InventoryLots", x => x.Id);
                    table.CheckConstraint("CK_InventoryLots_Dates", "ExpiryDate >= ArrivalDate");
                    table.CheckConstraint("CK_InventoryLots_Quantity", "Quantity >= 0");
                    table.ForeignKey(
                        name: "FK_InventoryLots_Medicines_MedicineId",
                        column: x => x.MedicineId,
                        principalTable: "Medicines",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Restrict);
                });

            migrationBuilder.CreateTable(
                name: "AnalysisRuns",
                columns: table => new
                {
                    Id = table.Column<int>(type: "INTEGER", nullable: false)
                        .Annotation("Sqlite:Autoincrement", true),
                    MedicineId = table.Column<int>(type: "INTEGER", nullable: false),
                    ScenarioId = table.Column<string>(type: "TEXT", nullable: false),
                    ReplicationId = table.Column<int>(type: "INTEGER", nullable: false),
                    SimulationDays = table.Column<int>(type: "INTEGER", nullable: false),
                    ForecastModel = table.Column<string>(type: "TEXT", maxLength: 50, nullable: false),
                    ForecastSource = table.Column<string>(type: "TEXT", maxLength: 10, nullable: false),
                    ForecastHorizon = table.Column<int>(type: "INTEGER", nullable: false),
                    PenaltyMultiplier = table.Column<double>(type: "REAL", nullable: false),
                    Status = table.Column<string>(type: "TEXT", maxLength: 30, nullable: false),
                    CreatedAtUtc = table.Column<DateTime>(type: "TEXT", nullable: false),
                    CompletedAtUtc = table.Column<DateTime>(type: "TEXT", nullable: true),
                    ErrorMessage = table.Column<string>(type: "TEXT", nullable: true),
                    InputSnapshotJson = table.Column<string>(type: "TEXT", nullable: false),
                    ForecastDiagnosticsJson = table.Column<string>(type: "TEXT", nullable: true),
                    CostReductionPct = table.Column<double>(type: "REAL", nullable: true),
                    ExpiryReductionPct = table.Column<double>(type: "REAL", nullable: true)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_AnalysisRuns", x => x.Id);
                    table.CheckConstraint("CK_AnalysisRuns_ReplicationId", "ReplicationId BETWEEN 1 AND 30");
                    table.CheckConstraint("CK_AnalysisRuns_SimulationDays", "SimulationDays BETWEEN 1 AND 365");
                    table.ForeignKey(
                        name: "FK_AnalysisRuns_Medicines_MedicineId",
                        column: x => x.MedicineId,
                        principalTable: "Medicines",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Restrict);
                    table.ForeignKey(
                        name: "FK_AnalysisRuns_Scenarios_ScenarioId",
                        column: x => x.ScenarioId,
                        principalTable: "Scenarios",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Restrict);
                });

            migrationBuilder.CreateTable(
                name: "ForecastResults",
                columns: table => new
                {
                    Id = table.Column<int>(type: "INTEGER", nullable: false)
                        .Annotation("Sqlite:Autoincrement", true),
                    AnalysisRunId = table.Column<int>(type: "INTEGER", nullable: false),
                    Model = table.Column<string>(type: "TEXT", maxLength: 50, nullable: false),
                    OriginDate = table.Column<DateOnly>(type: "TEXT", nullable: false),
                    Date = table.Column<DateOnly>(type: "TEXT", nullable: false),
                    HorizonDay = table.Column<int>(type: "INTEGER", nullable: false),
                    PredictedDemand = table.Column<double>(type: "REAL", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_ForecastResults", x => x.Id);
                    table.CheckConstraint("CK_ForecastResults_HorizonDay", "HorizonDay > 0");
                    table.CheckConstraint("CK_ForecastResults_PredictedDemand", "PredictedDemand >= 0");
                    table.ForeignKey(
                        name: "FK_ForecastResults_AnalysisRuns_AnalysisRunId",
                        column: x => x.AnalysisRunId,
                        principalTable: "AnalysisRuns",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Cascade);
                });

            migrationBuilder.CreateTable(
                name: "PlanningResults",
                columns: table => new
                {
                    Id = table.Column<int>(type: "INTEGER", nullable: false)
                        .Annotation("Sqlite:Autoincrement", true),
                    AnalysisRunId = table.Column<int>(type: "INTEGER", nullable: false),
                    PlanningDate = table.Column<DateOnly>(type: "TEXT", nullable: false),
                    PlanningDays = table.Column<int>(type: "INTEGER", nullable: false),
                    Status = table.Column<string>(type: "TEXT", maxLength: 50, nullable: false),
                    ObjectiveValue = table.Column<double>(type: "REAL", nullable: true),
                    BestBound = table.Column<double>(type: "REAL", nullable: true),
                    OptimalityGapPct = table.Column<double>(type: "REAL", nullable: true),
                    AttemptCount = table.Column<int>(type: "INTEGER", nullable: false),
                    RetryUsed = table.Column<bool>(type: "INTEGER", nullable: false),
                    SolverRuntime = table.Column<double>(type: "REAL", nullable: false),
                    PlannedOrderQuantity = table.Column<int>(type: "INTEGER", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_PlanningResults", x => x.Id);
                    table.ForeignKey(
                        name: "FK_PlanningResults_AnalysisRuns_AnalysisRunId",
                        column: x => x.AnalysisRunId,
                        principalTable: "AnalysisRuns",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Cascade);
                });

            migrationBuilder.CreateTable(
                name: "PolicyResults",
                columns: table => new
                {
                    Id = table.Column<int>(type: "INTEGER", nullable: false)
                        .Annotation("Sqlite:Autoincrement", true),
                    AnalysisRunId = table.Column<int>(type: "INTEGER", nullable: false),
                    Policy = table.Column<string>(type: "TEXT", maxLength: 100, nullable: false),
                    TotalDemand = table.Column<int>(type: "INTEGER", nullable: false),
                    FulfilledDemand = table.Column<int>(type: "INTEGER", nullable: false),
                    UnmetDemand = table.Column<int>(type: "INTEGER", nullable: false),
                    ServiceLevel = table.Column<double>(type: "REAL", nullable: true),
                    ServiceLevelPct = table.Column<double>(type: "REAL", nullable: true),
                    ExpiredQuantity = table.Column<int>(type: "INTEGER", nullable: false),
                    TotalOrderedQuantity = table.Column<int>(type: "INTEGER", nullable: false),
                    TotalDeliveredQuantity = table.Column<int>(type: "INTEGER", nullable: false),
                    PurchaseCost = table.Column<double>(type: "REAL", nullable: false),
                    FixedOrderCost = table.Column<double>(type: "REAL", nullable: false),
                    HoldingCost = table.Column<double>(type: "REAL", nullable: false),
                    StockoutCost = table.Column<double>(type: "REAL", nullable: false),
                    DisposalCost = table.Column<double>(type: "REAL", nullable: false),
                    MinStockShortfall = table.Column<int>(type: "INTEGER", nullable: false),
                    MinStockShortfallCost = table.Column<double>(type: "REAL", nullable: false),
                    ExpiryLossCost = table.Column<double>(type: "REAL", nullable: false),
                    TotalCost = table.Column<double>(type: "REAL", nullable: false),
                    SimulationDays = table.Column<int>(type: "INTEGER", nullable: false),
                    StockoutDays = table.Column<int>(type: "INTEGER", nullable: false),
                    OrderDays = table.Column<int>(type: "INTEGER", nullable: false),
                    FinalInventory = table.Column<int>(type: "INTEGER", nullable: false),
                    FinalPendingQuantity = table.Column<int>(type: "INTEGER", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_PolicyResults", x => x.Id);
                    table.ForeignKey(
                        name: "FK_PolicyResults_AnalysisRuns_AnalysisRunId",
                        column: x => x.AnalysisRunId,
                        principalTable: "AnalysisRuns",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Cascade);
                });

            migrationBuilder.CreateTable(
                name: "SimulationResults",
                columns: table => new
                {
                    Id = table.Column<int>(type: "INTEGER", nullable: false)
                        .Annotation("Sqlite:Autoincrement", true),
                    AnalysisRunId = table.Column<int>(type: "INTEGER", nullable: false),
                    Policy = table.Column<string>(type: "TEXT", maxLength: 100, nullable: false),
                    Date = table.Column<DateOnly>(type: "TEXT", nullable: false),
                    InitialInventory = table.Column<int>(type: "INTEGER", nullable: false),
                    DeliveredQuantity = table.Column<int>(type: "INTEGER", nullable: false),
                    DailyDemand = table.Column<int>(type: "INTEGER", nullable: false),
                    FulfilledDemand = table.Column<int>(type: "INTEGER", nullable: false),
                    UnmetDemand = table.Column<int>(type: "INTEGER", nullable: false),
                    ExpiredQuantity = table.Column<int>(type: "INTEGER", nullable: false),
                    RemainingInventory = table.Column<int>(type: "INTEGER", nullable: false),
                    OrderedQuantity = table.Column<int>(type: "INTEGER", nullable: false),
                    PendingQuantity = table.Column<int>(type: "INTEGER", nullable: false),
                    PurchaseCost = table.Column<double>(type: "REAL", nullable: false),
                    FixedOrderCost = table.Column<double>(type: "REAL", nullable: false),
                    HoldingCost = table.Column<double>(type: "REAL", nullable: false),
                    StockoutCost = table.Column<double>(type: "REAL", nullable: false),
                    DisposalCost = table.Column<double>(type: "REAL", nullable: false),
                    MinStockShortfall = table.Column<int>(type: "INTEGER", nullable: false),
                    MinStockShortfallCost = table.Column<double>(type: "REAL", nullable: false),
                    ExpiryLossCost = table.Column<double>(type: "REAL", nullable: false),
                    TotalCost = table.Column<double>(type: "REAL", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_SimulationResults", x => x.Id);
                    table.ForeignKey(
                        name: "FK_SimulationResults_AnalysisRuns_AnalysisRunId",
                        column: x => x.AnalysisRunId,
                        principalTable: "AnalysisRuns",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Cascade);
                });

            migrationBuilder.InsertData(
                table: "Scenarios",
                columns: new[] { "Id", "Description", "Name" },
                values: new object[,]
                {
                    { "S1", "Temel deney koşulları.", "Temel Senaryo" },
                    { "S2", "Talebin geçici olarak artması.", "Ani Talep Artışı" },
                    { "S3", "Tedarik sürelerinin uzaması.", "Uzayan Tedarik Süresi" },
                    { "S4", "Ürünlerin raf ömrünün kısalması.", "Kısalan Raf Ömrü" }
                });

            migrationBuilder.CreateIndex(
                name: "IX_AnalysisRuns_CreatedAtUtc",
                table: "AnalysisRuns",
                column: "CreatedAtUtc");

            migrationBuilder.CreateIndex(
                name: "IX_AnalysisRuns_MedicineId",
                table: "AnalysisRuns",
                column: "MedicineId");

            migrationBuilder.CreateIndex(
                name: "IX_AnalysisRuns_ScenarioId",
                table: "AnalysisRuns",
                column: "ScenarioId");

            migrationBuilder.CreateIndex(
                name: "IX_ForecastResults_AnalysisRunId_Model_OriginDate_Date",
                table: "ForecastResults",
                columns: new[] { "AnalysisRunId", "Model", "OriginDate", "Date" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_InventoryLots_MedicineId_LotId",
                table: "InventoryLots",
                columns: new[] { "MedicineId", "LotId" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_Medicines_SkuId",
                table: "Medicines",
                column: "SkuId",
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_PlanningResults_AnalysisRunId_PlanningDate",
                table: "PlanningResults",
                columns: new[] { "AnalysisRunId", "PlanningDate" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_PolicyResults_AnalysisRunId_Policy",
                table: "PolicyResults",
                columns: new[] { "AnalysisRunId", "Policy" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_SimulationResults_AnalysisRunId_Policy_Date",
                table: "SimulationResults",
                columns: new[] { "AnalysisRunId", "Policy", "Date" },
                unique: true);
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropTable(
                name: "ForecastResults");

            migrationBuilder.DropTable(
                name: "InventoryLots");

            migrationBuilder.DropTable(
                name: "PlanningResults");

            migrationBuilder.DropTable(
                name: "PolicyResults");

            migrationBuilder.DropTable(
                name: "SimulationResults");

            migrationBuilder.DropTable(
                name: "AnalysisRuns");

            migrationBuilder.DropTable(
                name: "Medicines");

            migrationBuilder.DropTable(
                name: "Scenarios");
        }
    }
}
