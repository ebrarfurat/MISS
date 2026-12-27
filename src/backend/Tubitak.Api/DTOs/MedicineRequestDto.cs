using System.ComponentModel.DataAnnotations;

namespace Tubitak.Api.DTOs;

public sealed class MedicineRequestDto
{
    [Required]
    [StringLength(200)]
    public string Name { get; set; } = string.Empty;

    // Talep parametreleri
    [Required]
    [StringLength(50)]
    public string DemandProfile { get; set; } = string.Empty;

    [Range(double.Epsilon, double.MaxValue)]
    public double MeanDailyDemand { get; set; }

    [Range(double.Epsilon, double.MaxValue)]
    public double K { get; set; }

    [Range(0.0, 1.0)]
    public double SeasonalityAmplitude { get; set; }

    // Tedarik ve raf ömrü parametreleri
    [Range(1, int.MaxValue)]
    public int NominalLeadTime { get; set; }

    [Required]
    [StringLength(50)]
    public string ShelfLifeClass { get; set; } = string.Empty;

    [Range(1, int.MaxValue)]
    public int ShelfLifeDays { get; set; }

    // Maliyet parametreleri
    [Required]
    [StringLength(50)]
    public string CostClass { get; set; } = string.Empty;

    [Range(double.Epsilon, double.MaxValue)]
    public double UnitPurchaseCost { get; set; }

    [Range(0.0, 1.0)]
    public double AnnualHoldingRate { get; set; }

    [Range(0.0, double.MaxValue)]
    public double FixedOrderCost { get; set; }

    [Range(0.0, 1.0)]
    public double DisposalRate { get; set; }

    // Kritik stok parametreleri
    [Required]
    [StringLength(50)]
    public string Criticality { get; set; } = string.Empty;

    [Range(0.0, double.MaxValue)]
    public double StockoutPenaltyMultiplier { get; set; }

    [Range(0, int.MaxValue)]
    public int MinStockDays { get; set; }
}