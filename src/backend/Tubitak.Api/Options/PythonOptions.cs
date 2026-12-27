namespace Tubitak.Api.Options;

public sealed class PythonOptions
{
    public const string SectionName = "Python";

    public string ProjectRoot { get; set; } = "../../..";

    public string ExecutablePath { get; set; } =
        ".venv/Scripts/python.exe";

    public string ModuleName { get; set; } =
        "src.analytics.runner";

    public int TimeoutSeconds { get; set; } = 600;
}