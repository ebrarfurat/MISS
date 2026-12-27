using Tubitak.Api.DTOs;

namespace Tubitak.Api.Interfaces;

public interface IMedicineService
{
    Task<List<MedicineResponseDto>> GetAllAsync(
        CancellationToken cancellationToken = default
    );

    Task<MedicineResponseDto> GetByIdAsync(
        int id,
        CancellationToken cancellationToken = default
    );

    Task<MedicineResponseDto> CreateAsync(
        MedicineRequestDto request,
        CancellationToken cancellationToken = default
    );

    Task<MedicineResponseDto> UpdateAsync(
        int id,
        MedicineRequestDto request,
        CancellationToken cancellationToken = default
    );

    Task DeleteAsync(
        int id,
        CancellationToken cancellationToken = default
    );
}