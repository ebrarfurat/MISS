using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Options;
using Microsoft.VisualBasic.FileIO;
using System.Globalization;
using System.Text.Json;
using Tubitak.Api.Options;

namespace Tubitak.Api.Controllers;

[ApiController]
[Route("api/research")]
public sealed class ResearchResultsController : ControllerBase
{
    private readonly string _resultsRoot;

    // Mevcut proje ayarlarından sonuç dizinini belirler.
    public ResearchResultsController(
        IOptions<PythonOptions> options,
        IWebHostEnvironment environment
    )
    {
        string projectRoot = Path.GetFullPath(
            options.Value.ProjectRoot,
            environment.ContentRootPath
        );

        _resultsRoot = Path.Combine(projectRoot, "results");
    }

    // Nihai tahmin performansları
    [HttpGet("forecast-metrics")]
    public IActionResult GetForecastMetrics()
    {
        return ReadCsv("final_forecast_metrics.csv");
    }

    // SMA, ARIMA ve XGBoost stok performansları
    [HttpGet("model-comparison")]
    public IActionResult GetModelComparison()
    {
        return ReadCsv("scenario_statistics.csv");
    }

    // Simple Reorder ve MIP karşılaştırması
    [HttpGet("policy-comparison")]
    public IActionResult GetPolicyComparison()
    {
        return ReadCsv("policy_final_report_table.csv");
    }

    // Politikaların göreceli performansları
    [HttpGet("policy-relative-comparison")]
    public IActionResult GetPolicyRelativeComparison()
    {
        return ReadCsv("policy_relative_comparison.csv");
    }

    // Araştırma hipotezleri
    [HttpGet("hypotheses")]
    public IActionResult GetHypotheses()
    {
        return ReadCsv("research_hypotheses.csv");
    }

    // Araştırmanın genel özeti
    [HttpGet("summary")]
    public IActionResult GetSummary()
    {
        string? path = FindResultFile(
            "research_summary.json"
        );

        if (path is null)
        {
            return NotFound(new
            {
                error = "Research summary was not found."
            });
        }

        using var document = JsonDocument.Parse(
            System.IO.File.ReadAllText(path)
        );

        return Ok(document.RootElement.Clone());
    }

    // Mevcut sonuç dosyasını bulur.
    private string? FindResultFile(string fileName)
    {
        if (!Directory.Exists(_resultsRoot))
        {
            return null;
        }

        var matches = Directory.GetFiles(
            _resultsRoot,
            fileName,
            System.IO.SearchOption.AllDirectories
        );

        if (matches.Length > 1)
        {
            throw new InvalidOperationException(
                $"Multiple result files found: {fileName}"
            );
        }

        return matches.SingleOrDefault();
    }

    // CSV sonuçlarını JSON formatına dönüştürür.
    private IActionResult ReadCsv(string fileName)
    {
        string? path = FindResultFile(fileName);

        if (path is null)
        {
            return NotFound(new
            {
                error = $"Result file not found: {fileName}"
            });
        }

        using var parser = new TextFieldParser(path);

        parser.TextFieldType = FieldType.Delimited;
        parser.SetDelimiters(",");
        parser.HasFieldsEnclosedInQuotes = true;

        string[]? headers = parser.ReadFields();

        if (headers is null)
        {
            return Ok(Array.Empty<object>());
        }

        var records =
            new List<Dictionary<string, object?>>();

        while (!parser.EndOfData)
        {
            string[]? fields = parser.ReadFields();

            if (fields is null)
            {
                continue;
            }

            if (fields.Length != headers.Length)
            {
                throw new InvalidDataException(
                    $"Invalid CSV row: {fileName}"
                );
            }

            var record =
                new Dictionary<string, object?>();

            for (int i = 0; i < headers.Length; i++)
            {
                record[headers[i]] =
                    ConvertValue(fields[i]);
            }

            records.Add(record);
        }

        return Ok(records);
    }

    // Sayısal değerlerin JSON içerisinde sayı kalmasını sağlar.
    private static object? ConvertValue(string value)
    {
        if (string.IsNullOrWhiteSpace(value) ||
            value.Equals(
                "NaN",
                StringComparison.OrdinalIgnoreCase
            ))
        {
            return null;
        }

        if (bool.TryParse(value, out bool boolean))
        {
            return boolean;
        }

        if (long.TryParse(
            value,
            NumberStyles.Integer,
            CultureInfo.InvariantCulture,
            out long integer
        ))
        {
            return integer;
        }

        if (double.TryParse(
            value,
            NumberStyles.Float,
            CultureInfo.InvariantCulture,
            out double number
        ))
        {
            return double.IsFinite(number)
                ? (object)number
                : null;
        }

        return value;
    }
}