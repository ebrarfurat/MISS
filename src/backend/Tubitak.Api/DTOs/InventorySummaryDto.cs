using System.Text.Json.Serialization;

namespace Tubitak.Api.DTOs;

public sealed class InventorySummaryDto
{
    [JsonPropertyName("scenario_id")]
    public string ScenarioId { get; set; } = string.Empty;

    [JsonPropertyName("sku_id")]
    public string SkuId { get; set; } = string.Empty;

    [JsonPropertyName("replication_id")]
    public int ReplicationId { get; set; }

    [JsonPropertyName("model")]
    public string Model { get; set; } = string.Empty;

    [JsonPropertyName("policy")]
    public string Policy { get; set; } = string.Empty;

    [JsonPropertyName("penalty_multiplier")]
    public double PenaltyMultiplier { get; set; }

    [JsonPropertyName("total_demand")]
    public int TotalDemand { get; set; }

    [JsonPropertyName("fulfilled_demand")]
    public int FulfilledDemand { get; set; }

    [JsonPropertyName("unmet_demand")]
    public int UnmetDemand { get; set; }

    [JsonPropertyName("service_level")]
    public double? ServiceLevel { get; set; }

    [JsonPropertyName("service_level_pct")]
    public double? ServiceLevelPct { get; set; }

    [JsonPropertyName("expired_quantity")]
    public int ExpiredQuantity { get; set; }

    [JsonPropertyName("total_ordered_quantity")]
    public int TotalOrderedQuantity { get; set; }

    [JsonPropertyName("total_delivered_quantity")]
    public int TotalDeliveredQuantity { get; set; }

    [JsonPropertyName("purchase_cost")]
    public double PurchaseCost { get; set; }

    [JsonPropertyName("fixed_order_cost")]
    public double FixedOrderCost { get; set; }

    [JsonPropertyName("holding_cost")]
    public double HoldingCost { get; set; }

    [JsonPropertyName("stockout_cost")]
    public double StockoutCost { get; set; }

    [JsonPropertyName("disposal_cost")]
    public double DisposalCost { get; set; }

    [JsonPropertyName("min_stock_shortfall")]
    public int MinStockShortfall { get; set; }

    [JsonPropertyName("min_stock_shortfall_cost")]
    public double MinStockShortfallCost { get; set; }

    [JsonPropertyName("expiry_loss_cost")]
    public double ExpiryLossCost { get; set; }

    [JsonPropertyName("total_cost")]
    public double TotalCost { get; set; }

    [JsonPropertyName("simulation_days")]
    public int SimulationDays { get; set; }

    [JsonPropertyName("stockout_days")]
    public int StockoutDays { get; set; }

    [JsonPropertyName("order_days")]
    public int OrderDays { get; set; }

    [JsonPropertyName("final_inventory")]
    public int FinalInventory { get; set; }

    [JsonPropertyName("final_pending_quantity")]
    public int FinalPendingQuantity { get; set; }
}