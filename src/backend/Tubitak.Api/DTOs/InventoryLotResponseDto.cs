namespace Tubitak.Api.DTOs;

public sealed class InventoryLotResponseDto
{
    public int Id { get; set; }

    public int MedicineId { get; set; }

    public string SkuId { get; set; } = string.Empty;

    public string ScenarioId { get; set; } = string.Empty;

    public string LotId { get; set; } = string.Empty;

    public int Quantity { get; set; }

    public DateOnly ArrivalDate { get; set; }

    public DateOnly ExpiryDate { get; set; }
}