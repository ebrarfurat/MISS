using Tubitak.Api.DTOs;

namespace Tubitak.Api.Interfaces;

public interface IInventoryService
{
    Task<InventorySummaryResponseDto> GetInventoryAsync(
        int medicineId,
        string scenarioId,
        CancellationToken cancellationToken = default
    );

    Task<InventoryLotResponseDto> GetLotAsync(
        int medicineId,
        int lotId,
        CancellationToken cancellationToken = default
    );

    Task<InventoryLotResponseDto> CreateLotAsync(
        int medicineId,
        InventoryLotRequestDto request,
        CancellationToken cancellationToken = default
    );

    Task<InventoryLotResponseDto> UpdateLotAsync(
        int medicineId,
        int lotId,
        InventoryLotRequestDto request,
        CancellationToken cancellationToken = default
    );

    Task DeleteLotAsync(
        int medicineId,
        int lotId,
        CancellationToken cancellationToken = default
    );
}