using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Mvc;
using Tubitak.Api.DTOs;
using Tubitak.Api.Interfaces;

namespace Tubitak.Api.Controllers;

[ApiController]
[Route("api/medicines/{medicineId:int}/lots")]
public sealed class InventoryController : ControllerBase
{
    private readonly IInventoryService _inventoryService;

    public InventoryController(
        IInventoryService inventoryService
    )
    {
        _inventoryService = inventoryService;
    }

    // Ürünün seçilen senaryodaki stoklarını getirir.
    [HttpGet]
    public async Task<ActionResult<InventorySummaryResponseDto>> GetInventory(
        int medicineId,
        CancellationToken cancellationToken,
        [FromQuery] string scenarioId = "S1"
    )
    {
        try
        {
            var inventory =
                await _inventoryService.GetInventoryAsync(
                    medicineId,
                    scenarioId,
                    cancellationToken
                );

            return Ok(inventory);
        }
        catch (KeyNotFoundException exception)
        {
            return NotFound(new
            {
                error = exception.Message
            });
        }
        catch (ArgumentException exception)
        {
            return BadRequest(new
            {
                error = exception.Message
            });
        }
        catch (InvalidOperationException exception)
        {
            return Conflict(new
            {
                error = exception.Message
            });
        }
    }

    // Belirli bir lotu getirir.
    [HttpGet("{lotId:int}")]
    public async Task<ActionResult<InventoryLotResponseDto>> GetLot(
        int medicineId,
        int lotId,
        CancellationToken cancellationToken
    )
    {
        try
        {
            var lot = await _inventoryService.GetLotAsync(
                medicineId,
                lotId,
                cancellationToken
            );

            return Ok(lot);
        }
        catch (KeyNotFoundException exception)
        {
            return NotFound(new
            {
                error = exception.Message
            });
        }
    }

    // Yeni başlangıç stok lotu oluşturur.
    [HttpPost]
    public async Task<ActionResult<InventoryLotResponseDto>> CreateLot(
        int medicineId,
        [FromBody] InventoryLotRequestDto request,
        CancellationToken cancellationToken
    )
    {
        try
        {
            var lot = await _inventoryService.CreateLotAsync(
                medicineId,
                request,
                cancellationToken
            );

            return CreatedAtAction(
                nameof(GetLot),
                new
                {
                    medicineId = lot.MedicineId,
                    lotId = lot.Id
                },
                lot
            );
        }
        catch (KeyNotFoundException exception)
        {
            return NotFound(new
            {
                error = exception.Message
            });
        }
        catch (ValidationException exception)
        {
            return BadRequest(new
            {
                error = exception.Message
            });
        }
        catch (ArgumentException exception)
        {
            return BadRequest(new
            {
                error = exception.Message
            });
        }
        catch (InvalidOperationException exception)
        {
            return Conflict(new
            {
                error = exception.Message
            });
        }
    }

    // Başlangıç stok lotunu günceller.
    [HttpPut("{lotId:int}")]
    public async Task<ActionResult<InventoryLotResponseDto>> UpdateLot(
        int medicineId,
        int lotId,
        [FromBody] InventoryLotRequestDto request,
        CancellationToken cancellationToken
    )
    {
        try
        {
            var lot = await _inventoryService.UpdateLotAsync(
                medicineId,
                lotId,
                request,
                cancellationToken
            );

            return Ok(lot);
        }
        catch (KeyNotFoundException exception)
        {
            return NotFound(new
            {
                error = exception.Message
            });
        }
        catch (ValidationException exception)
        {
            return BadRequest(new
            {
                error = exception.Message
            });
        }
        catch (ArgumentException exception)
        {
            return BadRequest(new
            {
                error = exception.Message
            });
        }
        catch (InvalidOperationException exception)
        {
            return Conflict(new
            {
                error = exception.Message
            });
        }
    }

    // Başlangıç stok lotunu siler.
    [HttpDelete("{lotId:int}")]
    public async Task<IActionResult> DeleteLot(
        int medicineId,
        int lotId,
        CancellationToken cancellationToken
    )
    {
        try
        {
            await _inventoryService.DeleteLotAsync(
                medicineId,
                lotId,
                cancellationToken
            );

            return NoContent();
        }
        catch (KeyNotFoundException exception)
        {
            return NotFound(new
            {
                error = exception.Message
            });
        }
        catch (InvalidOperationException exception)
        {
            return Conflict(new
            {
                error = exception.Message
            });
        }
    }
}