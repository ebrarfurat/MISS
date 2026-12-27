using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Tubitak.Api.Data;

namespace Tubitak.Api.Controllers;

[ApiController]
[Route("api/analysis/history")]
public sealed class AnalysisHistoryController : ControllerBase
{
    private readonly AppDbContext _context;

    public AnalysisHistoryController(AppDbContext context)
    {
        _context = context;
    }

    // Daha önce kaydedilen analizleri listeler.
    [HttpGet]
    public async Task<IActionResult> GetHistory(
        CancellationToken cancellationToken)
    {
        var history = await _context.AnalysisRuns
            .AsNoTracking()
            .OrderByDescending(x => x.Id)
            .Select(x => new
            {
                x.Id,
                x.MedicineId,
                x.Medicine.SkuId,
                MedicineName = x.Medicine.Name,
                x.Medicine.IsReferenceProduct,
                x.ScenarioId,
                x.ReplicationId,
                x.SimulationDays,
                x.ForecastModel,
                x.Status,
                x.CreatedAtUtc,
                x.CompletedAtUtc,
                x.CostReductionPct,
                x.ExpiryReductionPct
            })
            .ToListAsync(cancellationToken);

        return Ok(history);
    }

    // Seçilen analizin bütün kayıtlı sonuçlarını getirir.
    [HttpGet("{id:int}")]
    public async Task<IActionResult> GetAnalysis(
        int id,
        CancellationToken cancellationToken)
    {
        var analysis = await _context.AnalysisRuns
            .AsNoTracking()
            .AsSplitQuery()
            .Include(x => x.Medicine)
            .Include(x => x.ForecastResults)
            .Include(x => x.SimulationResults)
            .Include(x => x.PolicyResults)
            .Include(x => x.PlanningResults)
            .SingleOrDefaultAsync(
                x => x.Id == id,
                cancellationToken
            );

        if (analysis is null)
        {
            return NotFound(new
            {
                error = "Analysis was not found."
            });
        }

        return Ok(new
        {
            analysis.Id,
            analysis.MedicineId,
            analysis.Medicine.SkuId,
            MedicineName = analysis.Medicine.Name,
            analysis.Medicine.IsReferenceProduct,
            analysis.ScenarioId,
            analysis.ReplicationId,
            analysis.SimulationDays,
            analysis.ForecastModel,
            analysis.ForecastSource,
            analysis.ForecastHorizon,
            analysis.PenaltyMultiplier,
            analysis.Status,
            analysis.CreatedAtUtc,
            analysis.CompletedAtUtc,
            analysis.CostReductionPct,
            analysis.ExpiryReductionPct,
            analysis.InputSnapshotJson,
            analysis.ForecastDiagnosticsJson,

            forecast = analysis.ForecastResults
                .OrderBy(x => x.Date)
                .Select(x => new
                {
                    x.Model,
                    x.OriginDate,
                    x.Date,
                    x.HorizonDay,
                    x.PredictedDemand
                }),

            simulation = analysis.SimulationResults
                .OrderBy(x => x.Policy)
                .ThenBy(x => x.Date)
                .Select(x => new
                {
                    x.Policy,
                    x.Date,
                    x.InitialInventory,
                    x.DeliveredQuantity,
                    x.DailyDemand,
                    x.FulfilledDemand,
                    x.UnmetDemand,
                    x.ExpiredQuantity,
                    x.RemainingInventory,
                    x.OrderedQuantity,
                    x.PendingQuantity,
                    x.PurchaseCost,
                    x.FixedOrderCost,
                    x.HoldingCost,
                    x.StockoutCost,
                    x.DisposalCost,
                    x.MinStockShortfall,
                    x.MinStockShortfallCost,
                    x.ExpiryLossCost,
                    x.TotalCost
                }),

            policies = analysis.PolicyResults
                .Select(x => new
                {
                    x.Policy,
                    x.TotalDemand,
                    x.FulfilledDemand,
                    x.UnmetDemand,
                    x.ServiceLevel,
                    x.ServiceLevelPct,
                    x.ExpiredQuantity,
                    x.TotalOrderedQuantity,
                    x.TotalDeliveredQuantity,
                    x.PurchaseCost,
                    x.FixedOrderCost,
                    x.HoldingCost,
                    x.StockoutCost,
                    x.DisposalCost,
                    x.MinStockShortfall,
                    x.MinStockShortfallCost,
                    x.ExpiryLossCost,
                    x.TotalCost,
                    x.SimulationDays,
                    x.StockoutDays,
                    x.OrderDays,
                    x.FinalInventory,
                    x.FinalPendingQuantity
                }),

            planning = analysis.PlanningResults
                .OrderBy(x => x.PlanningDate)
                .Select(x => new
                {
                    x.PlanningDate,
                    x.PlanningDays,
                    x.Status,
                    x.ObjectiveValue,
                    x.BestBound,
                    x.OptimalityGapPct,
                    x.AttemptCount,
                    x.RetryUsed,
                    x.SolverRuntime,
                    x.PlannedOrderQuantity
                })
        });
    }
}