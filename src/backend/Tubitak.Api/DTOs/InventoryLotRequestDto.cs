using System.ComponentModel.DataAnnotations;

namespace Tubitak.Api.DTOs;

public sealed class InventoryLotRequestDto
{
    [Required]
    [RegularExpression(@"^S[1-4]$")]
    public string ScenarioId { get; set; } = "S1";

    [Required]
    [StringLength(100)]
    public string LotId { get; set; } = string.Empty;

    [Range(0, int.MaxValue)]
    public int Quantity { get; set; }

    [Required]
    public DateOnly? ArrivalDate { get; set; }

    [Required]
    public DateOnly? ExpiryDate { get; set; }
}