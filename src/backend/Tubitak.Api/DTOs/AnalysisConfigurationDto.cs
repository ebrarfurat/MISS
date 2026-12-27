using System.Text.Json.Serialization;

namespace Tubitak.Api.DTOs;

public sealed class AnalysisConfigurationDto
{
    [JsonPropertyName("forecast_model")]
    public string ForecastModel { get; set; } = string.Empty;

    [JsonPropertyName("forecast_source")]
    public string ForecastSource { get; set; } = string.Empty;

    [JsonPropertyName("forecast_horizon")]
    public int ForecastHorizon { get; set; }

    [JsonPropertyName("penalty_multiplier")]
    public double PenaltyMultiplier { get; set; }
}