using System.ComponentModel.DataAnnotations;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Tubitak.Api.DTOs;

public sealed class AnalysisRequestDto
{
    [Required]
    [RegularExpression(@"^S[1-4]$")]
    public string ScenarioId { get; set; } = "S1";

    [Required]
    [RegularExpression(
        @"^(SKU_(0[1-9]|1[0-9]|20)|USR_[a-fA-F0-9]{32})$"
    )]
    public string SkuId { get; set; } = string.Empty;

    [Range(1, 30)]
    public int ReplicationId { get; set; } = 1;

    [Range(1, 365)]
    public int SimulationDays { get; set; } = 14;

        [JsonPropertyName("analysis_mode")]
    public string? AnalysisMode { get; set; }

    [JsonPropertyName("simple_reorder_calibration")]
    public JsonElement? SimpleReorderCalibration { get; set; }
}