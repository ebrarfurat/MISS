using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Mvc;
using Tubitak.Api.DTOs;
using Tubitak.Api.Interfaces;

namespace Tubitak.Api.Controllers;

[ApiController]
[Route("api/medicines")]
public sealed class MedicinesController : ControllerBase
{
    private readonly IMedicineService _medicineService;

    public MedicinesController(
        IMedicineService medicineService
    )
    {
        _medicineService = medicineService;
    }

    // Bütün ürünleri listeler.
    [HttpGet]
    public async Task<ActionResult<List<MedicineResponseDto>>> GetAll(
        CancellationToken cancellationToken
    )
    {
        var medicines = await _medicineService.GetAllAsync(
            cancellationToken
        );

        return Ok(medicines);
    }

    // Belirli bir ürünü getirir.
    [HttpGet("{id:int}")]
    public async Task<ActionResult<MedicineResponseDto>> GetById(
        int id,
        CancellationToken cancellationToken
    )
    {
        try
        {
            var medicine = await _medicineService.GetByIdAsync(
                id,
                cancellationToken
            );

            return Ok(medicine);
        }
        catch (KeyNotFoundException exception)
        {
            return NotFound(new
            {
                error = exception.Message
            });
        }
    }

    // Yeni kullanıcı ürünü oluşturur.
    [HttpPost]
    public async Task<ActionResult<MedicineResponseDto>> Create(
        [FromBody] MedicineRequestDto request,
        CancellationToken cancellationToken
    )
    {
        try
        {
            var medicine = await _medicineService.CreateAsync(
                request,
                cancellationToken
            );

            return CreatedAtAction(
                nameof(GetById),
                new { id = medicine.Id },
                medicine
            );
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
    }

    // Mevcut kullanıcı ürününü günceller.
    [HttpPut("{id:int}")]
    public async Task<ActionResult<MedicineResponseDto>> Update(
        int id,
        [FromBody] MedicineRequestDto request,
        CancellationToken cancellationToken
    )
    {
        try
        {
            var medicine = await _medicineService.UpdateAsync(
                id,
                request,
                cancellationToken
            );

            return Ok(medicine);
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

    // Kullanıcı ürününü siler.
    [HttpDelete("{id:int}")]
    public async Task<IActionResult> Delete(
        int id,
        CancellationToken cancellationToken
    )
    {
        try
        {
            await _medicineService.DeleteAsync(
                id,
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