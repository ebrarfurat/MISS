namespace Tubitak.Api.Models;

public sealed class PolicyResult
{
    public int Id { get; set; }

    // Sonucun ait olduğu analiz
    public int AnalysisRunId { get; set; }

    public AnalysisRun AnalysisRun { get; set; } = null!;

    public string Policy { get; set; } = string.Empty;

    // Talep karşılama performansı
    public int TotalDemand { get; set; }

    public int FulfilledDemand { get; set; }

    public int UnmetDemand { get; set; }

    public double? ServiceLevel { get; set; }

    public double? ServiceLevelPct { get; set; }

    // Stok ve sipariş performansı
    public int ExpiredQuantity { get; set; }

    public int TotalOrderedQuantity { get; set; }

    public int TotalDeliveredQuantity { get; set; }

    // Toplam maliyet bileşenleri
    public double PurchaseCost { get; set; }

    public double FixedOrderCost { get; set; }

    public double HoldingCost { get; set; }

    public double StockoutCost { get; set; }

    public double DisposalCost { get; set; }

    public int MinStockShortfall { get; set; }

    public double MinStockShortfallCost { get; set; }

    public double ExpiryLossCost { get; set; }

    public double TotalCost { get; set; }

    // Simülasyon performansı
    public int SimulationDays { get; set; }

    public int StockoutDays { get; set; }

    public int OrderDays { get; set; }

    // Simülasyon sonundaki stok bilgileri
    public int FinalInventory { get; set; }

    public int FinalPendingQuantity { get; set; }
}