using System.Collections.Generic;
using System.Text.Json.Serialization;

namespace Tubitak.Api.DTOs;

public sealed class PolicyComparisonDto
{
    [JsonPropertyName("cost_reduction_pct")]
    public double? CostReductionPct { get; set; }

    [JsonPropertyName("expiry_reduction_pct")]
    public double? ExpiryReductionPct { get; set; }

    [JsonPropertyName("results")]
    public List<InventorySummaryDto> Results { get; set; } = new();
}