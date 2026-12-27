namespace Tubitak.Api.DTOs;

public sealed class MedicineResponseDto
{
    public int Id { get; set; }

    public string SkuId { get; set; } = string.Empty;

    public string Name { get; set; } = string.Empty;

    // Talep parametreleri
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

    // Ürün kayıt bilgileri
    public bool IsReferenceProduct { get; set; }

    public DateTime CreatedAtUtc { get; set; }
}