namespace Tubitak.Api.DTOs;

public sealed class InventorySummaryResponseDto
{
    public int MedicineId { get; set; }

    public string SkuId { get; set; } = string.Empty;

    public string ScenarioId { get; set; } = string.Empty;

    public bool IsReferenceProduct { get; set; }

    public int TotalQuantity { get; set; }

    public int LotCount { get; set; }

    public List<InventoryLotResponseDto> Lots { get; set; } =
        new();
}