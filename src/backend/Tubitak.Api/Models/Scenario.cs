namespace Tubitak.Api.Models;

public sealed class Scenario
{
    // S1, S2, S3 veya S4
    public string Id { get; set; } = string.Empty;

    public string Name { get; set; } = string.Empty;

    public string Description { get; set; } = string.Empty;
}