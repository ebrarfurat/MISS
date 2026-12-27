using System;
using System.Text.Json.Serialization;

namespace Tubitak.Api.DTOs;

public sealed class ForecastResultDto
{
    [JsonPropertyName("model")]
    public string Model { get; set; } = string.Empty;

    [JsonPropertyName("sku_id")]
    public string SkuId { get; set; } = string.Empty;

    [JsonPropertyName("origin_date")]
    public DateTime OriginDate { get; set; }

    [JsonPropertyName("date")]
    public DateTime Date { get; set; }

    [JsonPropertyName("horizon_day")]
    public int HorizonDay { get; set; }

    [JsonPropertyName("predicted_demand")]
    public double PredictedDemand { get; set; }
}