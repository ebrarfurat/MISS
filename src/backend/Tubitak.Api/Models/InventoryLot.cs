namespace Tubitak.Api.Models;

public sealed class InventoryLot
{
    public int Id { get; set; }

    // Lotun ait olduğu ilaç
    public int MedicineId { get; set; }

    public Medicine Medicine { get; set; } = null!;

    // Lotun ait olduğu deney senaryosu
    public string ScenarioId { get; set; } = string.Empty;

    public Scenario Scenario { get; set; } = null!;

    // Lot kimliği
    public string LotId { get; set; } = string.Empty;

    // Başlangıç stok miktarı
    public int Quantity { get; set; }

    // Stoğa giriş tarihi
    public DateOnly ArrivalDate { get; set; }

    // Son kullanma tarihi
    public DateOnly ExpiryDate { get; set; }
}