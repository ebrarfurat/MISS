namespace Tubitak.Api.Models;

public sealed class SimulationResult
{
    public int Id { get; set; }

    // Sonucun ait olduğu analiz
    public int AnalysisRunId { get; set; }

    public AnalysisRun AnalysisRun { get; set; } = null!;

    // Uygulanan stok politikası
    public string Policy { get; set; } = string.Empty;

    public DateOnly Date { get; set; }

    // Günlük stok ve talep bilgileri
    public int InitialInventory { get; set; }

    public int DeliveredQuantity { get; set; }

    public int DailyDemand { get; set; }

    public int FulfilledDemand { get; set; }

    public int UnmetDemand { get; set; }

    public int ExpiredQuantity { get; set; }

    public int RemainingInventory { get; set; }

    public int OrderedQuantity { get; set; }

    public int PendingQuantity { get; set; }

    // Günlük maliyet bileşenleri
    public double PurchaseCost { get; set; }

    public double FixedOrderCost { get; set; }

    public double HoldingCost { get; set; }

    public double StockoutCost { get; set; }

    public double DisposalCost { get; set; }

    // Minimum stok seviyesi bilgileri
    public int MinStockShortfall { get; set; }

    public double MinStockShortfallCost { get; set; }

    // Miat kaybı ve toplam maliyet
    public double ExpiryLossCost { get; set; }

    public double TotalCost { get; set; }
}