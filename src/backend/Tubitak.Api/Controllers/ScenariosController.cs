using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Tubitak.Api.Data;
using Tubitak.Api.DTOs;

namespace Tubitak.Api.Controllers;

[ApiController]
[Route("api/scenarios")]
public sealed class ScenariosController : ControllerBase
{
    private readonly AppDbContext _context;

    public ScenariosController(
        AppDbContext context
    )
    {
        _context = context;
    }

    // Dört bilimsel deney senaryosunu listeler.
    [HttpGet]
    public async Task<ActionResult<List<ScenarioResponseDto>>> GetAll(
        CancellationToken cancellationToken
    )
    {
        var scenarios = await _context.Scenarios
            .AsNoTracking()
            .OrderBy(x => x.Id)
            .Select(x => new ScenarioResponseDto
            {
                Id = x.Id,
                Name = x.Name,
                Description = x.Description
            })
            .ToListAsync(cancellationToken);

        return Ok(scenarios);
    }

    // Belirli bir deney senaryosunu getirir.
    [HttpGet("{id}")]
    public async Task<ActionResult<ScenarioResponseDto>> GetById(
        string id,
        CancellationToken cancellationToken
    )
    {
        var scenario = await _context.Scenarios
            .AsNoTracking()
            .Where(x => x.Id == id)
            .Select(x => new ScenarioResponseDto
            {
                Id = x.Id,
                Name = x.Name,
                Description = x.Description
            })
            .SingleOrDefaultAsync(cancellationToken);

        if (scenario is null)
        {
            return NotFound(new
            {
                error = "Scenario was not found."
            });
        }

        return Ok(scenario);
    }
}