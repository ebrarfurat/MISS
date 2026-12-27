namespace Tubitak.Api.Models;

public sealed class Medicine
{
    public int Id { get; set; }

    // Ürün kimlik bilgileri
    public string SkuId { get; set; } = string.Empty;

    public string Name { get; set; } = string.Empty;

    // Talep üretim parametreleri
    public string DemandProfile { get; set; } = string.Empty;

    public double MeanDailyDemand { get; set; }

    public double K { get; set; }

    public double SeasonalityAmplitude { get; set; }

    // Tedarik ve raf ömrü parametreleri
    public int NominalLeadTime { get; set; }

    public string ShelfLifeClass { get; set; } = string.Empty;

    public int ShelfLifeDays { get; set; }

    // Maliyet parametreleri
    public string CostClass { get; set; } = string.Empty;

    public double UnitPurchaseCost { get; set; }

    public double AnnualHoldingRate { get; set; }

    public double FixedOrderCost { get; set; }

    public double DisposalRate { get; set; }

    // Kritik stok parametreleri
    public string Criticality { get; set; } = string.Empty;

    public double StockoutPenaltyMultiplier { get; set; }

    public int MinStockDays { get; set; }

    // Ürünün referans veri setine ait olup olmadığı
    public bool IsReferenceProduct { get; set; }

    // Geçmiş kayıtları koruyarak ürünü pasif hale getirir.
    public bool IsDeleted { get; set; } = false;

    // Kayıt oluşturulma zamanı
    public DateTime CreatedAtUtc { get; set; } = DateTime.UtcNow;

    // İlaçla ilişkili stok lotları
    public ICollection<InventoryLot> InventoryLots { get; set; } =
        new List<InventoryLot>();
}