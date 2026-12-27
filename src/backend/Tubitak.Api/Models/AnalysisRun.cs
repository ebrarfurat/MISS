namespace Tubitak.Api.Models;

public sealed class AnalysisRun
{
    public int Id { get; set; }

    // Analizin gerçekleştirildiği ilaç
    public int MedicineId { get; set; }

    public Medicine Medicine { get; set; } = null!;

    // Seçilen deney senaryosu
    public string ScenarioId { get; set; } = string.Empty;

    public Scenario Scenario { get; set; } = null!;

    // Analiz parametreleri
    public int ReplicationId { get; set; }

    public int SimulationDays { get; set; }

    public string ForecastModel { get; set; } = string.Empty;

    public string ForecastSource { get; set; } = string.Empty;

    public int ForecastHorizon { get; set; }

    public double PenaltyMultiplier { get; set; }

    // Analiz durum bilgileri
    public string Status { get; set; } = "Pending";

    public DateTime CreatedAtUtc { get; set; } = DateTime.UtcNow;

    public DateTime? CompletedAtUtc { get; set; }

    public string? ErrorMessage { get; set; }

    // Analiz sırasında kullanılan parametrelerin kopyası
    public string InputSnapshotJson { get; set; } = string.Empty;

    // Tahmin modelinin tanısal bilgileri
    public string? ForecastDiagnosticsJson { get; set; }

    // Politikalar arasındaki karşılaştırma
    public double? CostReductionPct { get; set; }

    public double? ExpiryReductionPct { get; set; }

    // Analize ait sonuç kayıtları
    public ICollection<ForecastResult> ForecastResults { get; set; } =
        new List<ForecastResult>();

    public ICollection<SimulationResult> SimulationResults { get; set; } =
        new List<SimulationResult>();

    public ICollection<PolicyResult> PolicyResults { get; set; } =
        new List<PolicyResult>();

    public ICollection<PlanningResult> PlanningResults { get; set; } =
        new List<PlanningResult>();
}