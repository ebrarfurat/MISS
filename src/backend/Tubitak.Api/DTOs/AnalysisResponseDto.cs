using System.Collections.Generic;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Tubitak.Api.DTOs;

public sealed class AnalysisResponseDto
{
    [JsonPropertyName("analysis_run_id")]
    public int? AnalysisRunId { get; set; }

    [JsonPropertyName("analysis_mode")]
    public string? AnalysisMode { get; set; }

    [JsonPropertyName("simple_reorder_calibration")]
    public JsonElement? SimpleReorderCalibration { get; set; }
    
    [JsonPropertyName("success")]
    public bool Success { get; set; }

    [JsonPropertyName("request")]
    public JsonElement? Request { get; set; }

    [JsonPropertyName("configuration")]
    public AnalysisConfigurationDto? Configuration { get; set; }

    [JsonPropertyName("forecast")]
    public List<ForecastResultDto> Forecast { get; set; } = new();

    [JsonPropertyName("forecast_diagnostics")]
    public JsonElement? ForecastDiagnostics { get; set; }

    [JsonPropertyName("simple_reorder")]
    public JsonElement? SimpleReorder { get; set; }

    [JsonPropertyName("weekly_mip")]
    public JsonElement? WeeklyMip { get; set; }

    [JsonPropertyName("comparison")]
    public PolicyComparisonDto? Comparison { get; set; }

    [JsonPropertyName("error")]
    public string? Error { get; set; }

    [JsonPropertyName("error_type")]
    public string? ErrorType { get; set; }
}
