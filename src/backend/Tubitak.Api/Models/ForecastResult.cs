namespace Tubitak.Api.Models;

public sealed class ForecastResult
{
    public int Id { get; set; }

    // Sonucun ait olduğu analiz
    public int AnalysisRunId { get; set; }

    public AnalysisRun AnalysisRun { get; set; } = null!;

    // Tahmin modeli
    public string Model { get; set; } = string.Empty;

    // Tahminin oluşturulduğu tarih
    public DateOnly OriginDate { get; set; }

    // Talebin tahmin edildiği tarih
    public DateOnly Date { get; set; }

    // Tahmin ufkundaki gün
    public int HorizonDay { get; set; }

    // Tahmin edilen talep miktarı
    public double PredictedDemand { get; set; }
}