namespace Tubitak.Api.Models;

public sealed class PlanningResult
{
    public int Id { get; set; }

    // Sonucun ait olduğu analiz
    public int AnalysisRunId { get; set; }

    public AnalysisRun AnalysisRun { get; set; } = null!;

    // Planlama bilgileri
    public DateOnly PlanningDate { get; set; }

    public int PlanningDays { get; set; }

    // MIP çözüm durumu
    public string Status { get; set; } = string.Empty;

    public double? ObjectiveValue { get; set; }

    public double? BestBound { get; set; }

    public double? OptimalityGapPct { get; set; }

    // Çözücü çalışma bilgileri
    public int AttemptCount { get; set; }

    public bool RetryUsed { get; set; }

    public double SolverRuntime { get; set; }

    // Planlanan sipariş miktarı
    public int PlannedOrderQuantity { get; set; }
}