using Microsoft.AspNetCore.Mvc;
using Tubitak.Api.DTOs;
using Tubitak.Api.Interfaces;

namespace Tubitak.Api.Controllers;

[ApiController]
[Route("api/analysis")]
public sealed class AnalysisController : ControllerBase
{
    private readonly IPythonAnalyticsService _analyticsService;

    private readonly ILogger<AnalysisController> _logger;

    public AnalysisController(
        IPythonAnalyticsService analyticsService,
        ILogger<AnalysisController> logger
    )
    {
        _analyticsService = analyticsService;
        _logger = logger;
    }

    // API'nin çalışma durumunu kontrol eder.
    [HttpGet("health")]
    public IActionResult Health()
    {
        return Ok(new
        {
            status = "healthy",
            service = "Tubitak API"
        });
    }

    // Python analitik motorunu çalıştırır.
    [HttpPost("run")]
    public async Task<ActionResult<AnalysisResponseDto>> Run(
        [FromBody] AnalysisRequestDto request,
        CancellationToken cancellationToken
    )
    {
        try
        {
            var result = await _analyticsService.RunAnalysisAsync(
                request,
                cancellationToken
            );

            return Ok(result);
        }
        catch (OperationCanceledException)
            when (cancellationToken.IsCancellationRequested)
        {
            throw;
        }
        catch (KeyNotFoundException exception)
        {
            return NotFound(new
            {
                success = false,
                error = exception.Message
            });
        }
        catch (TimeoutException exception)
        {
            _logger.LogWarning(
                exception,
                "Analysis timed out."
            );

            return StatusCode(
                StatusCodes.Status504GatewayTimeout,
                new
                {
                    success = false,
                    error = "Analysis exceeded the time limit."
                }
            );
        }
        catch (Exception exception)
        {
            _logger.LogError(
                exception,
                "Analysis execution failed."
            );

            return StatusCode(
                StatusCodes.Status500InternalServerError,
                new
                {
                    success = false,
                    error = "Analysis execution failed."
                }
            );
        }
    }
}
