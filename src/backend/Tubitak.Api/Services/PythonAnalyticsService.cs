using System.Diagnostics;
using System.Globalization;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Options;
using Microsoft.EntityFrameworkCore;
using Tubitak.Api.Data;
using Tubitak.Api.DTOs;
using Tubitak.Api.Interfaces;
using Tubitak.Api.Options;
using Tubitak.Api.Models;

namespace Tubitak.Api.Services;

public sealed class PythonAnalyticsService
    : IPythonAnalyticsService
{
    private readonly AppDbContext _context;
    private readonly PythonOptions _options;
    private readonly IWebHostEnvironment _environment;
    private readonly ILogger<PythonAnalyticsService> _logger;

    // Aynı anda yalnızca bir analizin çalışmasını sağlar.
    private static readonly SemaphoreSlim AnalysisLock =
        new(1, 1);

    public PythonAnalyticsService(
        AppDbContext context,
        IOptions<PythonOptions> options,
        IWebHostEnvironment environment,
        ILogger<PythonAnalyticsService> logger
    )
    {
        _context = context;
        _options = options.Value;
        _environment = environment;
        _logger = logger;
    }

    public async Task<AnalysisResponseDto> RunAnalysisAsync(
        AnalysisRequestDto request,
        CancellationToken cancellationToken = default
    )
    {
        await AnalysisLock.WaitAsync(cancellationToken);

        try
        {
            return await ExecutePythonAsync(
                request,
                cancellationToken
            );
        }
        finally
        {
            AnalysisLock.Release();
        }
    }

    private async Task<AnalysisResponseDto> ExecutePythonAsync(
        AnalysisRequestDto request,
        CancellationToken cancellationToken
    )
    {
        // Ürünü ve seçilen senaryonun başlangıç lotlarını birlikte okur.
        var medicine = await _context.Medicines
            .AsNoTracking()
            .Include(x => x.InventoryLots.Where(
                lot => lot.ScenarioId == request.ScenarioId
        ))
        .SingleOrDefaultAsync(
            x => x.SkuId == request.SkuId && !x.IsDeleted,
            cancellationToken
        );

        if (medicine is null)
        {
            throw new KeyNotFoundException(
            "Ürün bulunamadı veya silinmiş."
            );
        }

        // Referans ürünler mevcut CSV akışını kullanmaya devam eder.
        var createdAtUtc = DateTime.UtcNow;
        string productSnapshot = JsonSerializer.Serialize(new
            {
                product = new
                {
                    sku_id = medicine.SkuId,
                    demand_profile = medicine.DemandProfile,
                    mean_daily_demand = medicine.MeanDailyDemand,
                    k = medicine.K,
                    seasonality_amplitude = medicine.SeasonalityAmplitude,
                    nominal_lead_time = medicine.NominalLeadTime,
                    shelf_life_class = medicine.ShelfLifeClass,
                    shelf_life_days = medicine.ShelfLifeDays,
                    cost_class = medicine.CostClass,
                    unit_purchase_cost = medicine.UnitPurchaseCost,
                    annual_holding_rate = medicine.AnnualHoldingRate,
                    fixed_order_cost = medicine.FixedOrderCost,
                    disposal_rate = medicine.DisposalRate,
                    criticality = medicine.Criticality,
                    stockout_penalty_multiplier = medicine.StockoutPenaltyMultiplier,
                    min_stock_days = medicine.MinStockDays
                },
                lots = medicine.InventoryLots
                    .OrderBy(x => x.ExpiryDate)
                    .ThenBy(x => x.LotId)
                    .Select(x => new
                    {
                        scenario_id = x.ScenarioId,
                        lot_id = x.LotId,
                        quantity = x.Quantity,
                        arrival_date = x.ArrivalDate.ToString(
                            "yyyy-MM-dd", CultureInfo.InvariantCulture),
                        expiry_date = x.ExpiryDate.ToString(
                            "yyyy-MM-dd", CultureInfo.InvariantCulture)
                    }).ToArray()
            });
        string? customJson = medicine.IsReferenceProduct ? null : productSnapshot;

        // Projenin ana dizinini belirler.
        string projectRoot = Path.GetFullPath(
            _options.ProjectRoot,
            _environment.ContentRootPath
        );

        string pythonPath = Path.GetFullPath(
            _options.ExecutablePath,
            projectRoot
        );

        if (!Directory.Exists(projectRoot))
        {
            throw new DirectoryNotFoundException(
                "Python project directory was not found."
            );
        }

        if (!File.Exists(pythonPath))
        {
            throw new FileNotFoundException(
                "Python executable was not found.",
                pythonPath
            );
        }

        // Python sürecinin çalışma ayarları
        var startInfo = new ProcessStartInfo
        {
            FileName = pythonPath,
            WorkingDirectory = projectRoot,
            UseShellExecute = false,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8
        };

        startInfo.ArgumentList.Add("-m");
        startInfo.ArgumentList.Add(_options.ModuleName);

        if (customJson is not null)
        {
            startInfo.RedirectStandardInput = true;
            startInfo.StandardInputEncoding = new UTF8Encoding(false);
            startInfo.ArgumentList.Add("--custom-input");
        }

        startInfo.Environment["PYTHONIOENCODING"] = "utf-8";

        // Python modülünü ve analiz parametrelerini ekler.

        startInfo.ArgumentList.Add("--scenario");
        startInfo.ArgumentList.Add(request.ScenarioId);

        startInfo.ArgumentList.Add("--sku");
        startInfo.ArgumentList.Add(request.SkuId);

        startInfo.ArgumentList.Add("--replication");

        startInfo.ArgumentList.Add(
            request.ReplicationId.ToString(
                CultureInfo.InvariantCulture
            )
        );

        startInfo.ArgumentList.Add("--days");

        startInfo.ArgumentList.Add(
            request.SimulationDays.ToString(
                CultureInfo.InvariantCulture
            )
        );

        using var process = new Process
        {
            StartInfo = startInfo
        };

        using var timeoutSource =
            CancellationTokenSource.CreateLinkedTokenSource(
                cancellationToken
            );

        timeoutSource.CancelAfter(
            TimeSpan.FromSeconds(_options.TimeoutSeconds)
        );

        _logger.LogInformation(
            "Starting analysis: {Scenario}, {Sku}, " +
            "Replication: {Replication}, Days: {Days}",
            request.ScenarioId,
            request.SkuId,
            request.ReplicationId,
            request.SimulationDays
        );

        cancellationToken.ThrowIfCancellationRequested();

        if (!process.Start())
        {
            throw new InvalidOperationException(
                "Python process could not be started."
            );
        }

        string output;
        string errorOutput;

        try
        {
            // Standart çıktı ve hata akışlarını birlikte okur.
            Task<string> outputTask =
                process.StandardOutput.ReadToEndAsync();

            Task<string> errorTask =
                process.StandardError.ReadToEndAsync();

            // JSON girdisini gönderir ve EOF ile Python'un okumayı bitirmesini sağlar.
            if (customJson is not null)
            {
                await process.StandardInput.WriteAsync(
                    customJson.AsMemory(), timeoutSource.Token
                );
                await process.StandardInput.FlushAsync(timeoutSource.Token);
                process.StandardInput.Close();
            }

            await process.WaitForExitAsync(
                timeoutSource.Token
            );

            output = await outputTask.WaitAsync(
                timeoutSource.Token
            );

            errorOutput = await errorTask.WaitAsync(
                timeoutSource.Token
            );
        }
        catch (OperationCanceledException)
        {
            await StopProcessAsync(process);

            if (cancellationToken.IsCancellationRequested)
            {
                throw;
            }

            throw new TimeoutException(
                "Python analysis exceeded the time limit."
            );
        }
        catch
        {
            await StopProcessAsync(process);
            throw;
        }

        if (!string.IsNullOrWhiteSpace(errorOutput))
        {
            _logger.LogWarning(
                "Python stderr: {ErrorOutput}",
                errorOutput
            );
        }

        // JSON çıktısını C# nesnesine dönüştürür.
        AnalysisResponseDto response;

        try
        {
            response =
                JsonSerializer.Deserialize<AnalysisResponseDto>(
                    output
                )
                ?? throw new InvalidOperationException(
                    "Python returned an empty response."
                );
        }
        catch (JsonException exception)
        {
            throw new InvalidOperationException(
                "Python returned invalid JSON.",
                exception
            );
        }

        if (process.ExitCode != 0 || !response.Success)
        {
            _logger.LogError(
                "Python analysis failed. Exit code: {ExitCode}, " +
                "Error: {Error}",
                process.ExitCode,
                response.Error
            );

            throw new InvalidOperationException(
                "Python analysis failed."
            );
        }

        _logger.LogInformation(
            "Python analysis completed successfully."
        );

        response.AnalysisRunId = await SaveAnalysisAsync(
            medicine.Id, request, output, productSnapshot,
            medicine.IsReferenceProduct, createdAtUtc, cancellationToken);

        return response;
    }

    // Başarılı analizin tamamını tek SaveChanges işlemiyle saklar.
    private async Task<int> SaveAnalysisAsync(
        int medicineId, AnalysisRequestDto request, string output,
        string productSnapshot, bool isReference, DateTime createdAtUtc,
        CancellationToken cancellationToken)
    {
        using var document = JsonDocument.Parse(output);
        using var snapshot = JsonDocument.Parse(productSnapshot);
        var root = document.RootElement;
        var configuration = root.GetProperty("configuration");
        var comparison = root.GetProperty("comparison");
        var run = new AnalysisRun
        {
            MedicineId = medicineId,
            ScenarioId = request.ScenarioId,
            ReplicationId = request.ReplicationId,
            SimulationDays = request.SimulationDays,
            ForecastModel = ReadString(configuration, "forecast_model"),
            ForecastSource = ReadString(configuration, "forecast_source"),
            ForecastHorizon = configuration.GetProperty("forecast_horizon").GetInt32(),
            PenaltyMultiplier = configuration.GetProperty("penalty_multiplier").GetDouble(),
            Status = "Completed",
            CreatedAtUtc = createdAtUtc,
            CompletedAtUtc = DateTime.UtcNow,
            InputSnapshotJson = JsonSerializer.Serialize(new
            {
                analysis_mode = ReadString(root, "analysis_mode"),
                input_source = isReference ? "reference_csv" : "sqlite",
                request = root.GetProperty("request"),
                configuration,
                product = snapshot.RootElement.GetProperty("product"),
                lots = snapshot.RootElement.GetProperty("lots"),
                simple_reorder_calibration = root.GetProperty("simple_reorder_calibration")
            }),
            ForecastDiagnosticsJson = root.GetProperty("forecast_diagnostics").GetRawText(),
            CostReductionPct = ReadNullableDouble(comparison, "cost_reduction_pct"),
            ExpiryReductionPct = ReadNullableDouble(comparison, "expiry_reduction_pct")
        };

        foreach (var item in root.GetProperty("forecast").EnumerateArray())
            run.ForecastResults.Add(MapForecastResult(item));

        foreach (var policyKey in new[] { "simple_reorder", "weekly_mip" })
        {
            var policy = root.GetProperty(policyKey);
            foreach (var item in policy.GetProperty("daily_results").EnumerateArray())
                run.SimulationResults.Add(MapSimulationResult(item));
            run.PolicyResults.Add(MapPolicyResult(policy.GetProperty("summary")));
        }

        foreach (var item in root.GetProperty("weekly_mip")
                     .GetProperty("planning_records").EnumerateArray())
            run.PlanningResults.Add(MapPlanningResult(item));

        if (run.ForecastResults.Count != run.ForecastHorizon ||
            run.SimulationResults.Count != 2 * request.SimulationDays ||
            run.PolicyResults.Count != 2 ||
            run.PlanningResults.Count != (request.SimulationDays + 6) / 7)
            throw new InvalidOperationException("Analysis result counts are inconsistent.");

        _context.AnalysisRuns.Add(run);
        await _context.SaveChangesAsync(cancellationToken);
        _logger.LogInformation("Analysis saved: {AnalysisRunId}", run.Id);
        return run.Id;
    }

    private static string ReadString(JsonElement item, string name) =>
        item.GetProperty(name).GetString()
        ?? throw new InvalidOperationException($"Missing string: {name}");

    private static double? ReadNullableDouble(JsonElement item, string name)
    {
        var value = item.GetProperty(name);
        return value.ValueKind == JsonValueKind.Null ? null : value.GetDouble();
    }

    private static ForecastResult MapForecastResult(JsonElement item) =>
        new()
        {
            Model = ReadString(item, "model"),
            OriginDate = DateOnly.FromDateTime(item.GetProperty("origin_date").GetDateTime()),
            Date = DateOnly.FromDateTime(item.GetProperty("date").GetDateTime()),
            HorizonDay = item.GetProperty("horizon_day").GetInt32(),
            PredictedDemand = item.GetProperty("predicted_demand").GetDouble()
        };

    private static SimulationResult MapSimulationResult(JsonElement item) =>
        new()
        {
            Policy = ReadString(item, "policy"),
            Date = DateOnly.FromDateTime(item.GetProperty("date").GetDateTime()),
            InitialInventory = item.GetProperty("initial_inventory").GetInt32(),
            DeliveredQuantity = item.GetProperty("delivered_quantity").GetInt32(),
            DailyDemand = item.GetProperty("daily_demand").GetInt32(),
            FulfilledDemand = item.GetProperty("fulfilled_demand").GetInt32(),
            UnmetDemand = item.GetProperty("unmet_demand").GetInt32(),
            ExpiredQuantity = item.GetProperty("expired_quantity").GetInt32(),
            RemainingInventory = item.GetProperty("remaining_inventory").GetInt32(),
            OrderedQuantity = item.GetProperty("ordered_quantity").GetInt32(),
            PendingQuantity = item.GetProperty("pending_quantity").GetInt32(),
            PurchaseCost = item.GetProperty("purchase_cost").GetDouble(),
            FixedOrderCost = item.GetProperty("fixed_order_cost").GetDouble(),
            HoldingCost = item.GetProperty("holding_cost").GetDouble(),
            StockoutCost = item.GetProperty("stockout_cost").GetDouble(),
            DisposalCost = item.GetProperty("disposal_cost").GetDouble(),
            MinStockShortfall = item.GetProperty("min_stock_shortfall").GetInt32(),
            MinStockShortfallCost = item.GetProperty("min_stock_shortfall_cost").GetDouble(),
            ExpiryLossCost = item.GetProperty("expiry_loss_cost").GetDouble(),
            TotalCost = item.GetProperty("total_cost").GetDouble()
        };

    private static PolicyResult MapPolicyResult(JsonElement item) =>
        new()
        {
            Policy = ReadString(item, "policy"),
            TotalDemand = item.GetProperty("total_demand").GetInt32(),
            FulfilledDemand = item.GetProperty("fulfilled_demand").GetInt32(),
            UnmetDemand = item.GetProperty("unmet_demand").GetInt32(),
            ServiceLevel = ReadNullableDouble(item, "service_level"),
            ServiceLevelPct = ReadNullableDouble(item, "service_level_pct"),
            ExpiredQuantity = item.GetProperty("expired_quantity").GetInt32(),
            TotalOrderedQuantity = item.GetProperty("total_ordered_quantity").GetInt32(),
            TotalDeliveredQuantity = item.GetProperty("total_delivered_quantity").GetInt32(),
            PurchaseCost = item.GetProperty("purchase_cost").GetDouble(),
            FixedOrderCost = item.GetProperty("fixed_order_cost").GetDouble(),
            HoldingCost = item.GetProperty("holding_cost").GetDouble(),
            StockoutCost = item.GetProperty("stockout_cost").GetDouble(),
            DisposalCost = item.GetProperty("disposal_cost").GetDouble(),
            MinStockShortfall = item.GetProperty("min_stock_shortfall").GetInt32(),
            MinStockShortfallCost = item.GetProperty("min_stock_shortfall_cost").GetDouble(),
            ExpiryLossCost = item.GetProperty("expiry_loss_cost").GetDouble(),
            TotalCost = item.GetProperty("total_cost").GetDouble(),
            SimulationDays = item.GetProperty("simulation_days").GetInt32(),
            StockoutDays = item.GetProperty("stockout_days").GetInt32(),
            OrderDays = item.GetProperty("order_days").GetInt32(),
            FinalInventory = item.GetProperty("final_inventory").GetInt32(),
            FinalPendingQuantity = item.GetProperty("final_pending_quantity").GetInt32()
        };

    private static PlanningResult MapPlanningResult(JsonElement item) =>
        new()
        {
            PlanningDate = DateOnly.FromDateTime(item.GetProperty("planning_date").GetDateTime()),
            PlanningDays = item.GetProperty("planning_days").GetInt32(),
            Status = ReadString(item, "status"),
            ObjectiveValue = ReadNullableDouble(item, "objective_value"),
            BestBound = ReadNullableDouble(item, "best_bound"),
            OptimalityGapPct = ReadNullableDouble(item, "optimality_gap_pct"),
            AttemptCount = item.GetProperty("attempt_count").GetInt32(),
            RetryUsed = item.GetProperty("retry_used").GetBoolean(),
            SolverRuntime = item.GetProperty("solver_runtime").GetDouble(),
            PlannedOrderQuantity = item.GetProperty("planned_order_quantity").GetInt32()
        };

    // İptal durumunda Python sürecini durdurur.
    private static async Task StopProcessAsync(
        Process process
    )
    {
        try
        {
            if (!process.HasExited)
            {
                process.Kill(entireProcessTree: true);
            }

            await process.WaitForExitAsync();
        }
        catch (InvalidOperationException)
        {
            // Süreç zaten sonlanmış olabilir.
        }
    }
}
