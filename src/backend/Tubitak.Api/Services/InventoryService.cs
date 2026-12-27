using Microsoft.EntityFrameworkCore;
using Tubitak.Api.Data;
using Tubitak.Api.DTOs;
using Tubitak.Api.Interfaces;
using Tubitak.Api.Models;

namespace Tubitak.Api.Services;

public sealed class InventoryService : IInventoryService
{
    private readonly AppDbContext _context;

    public InventoryService(AppDbContext context)
    {
        _context = context;
    }

    // Ürünün seçilen senaryodaki başlangıç stoklarını getirir.
    public async Task<InventorySummaryResponseDto> GetInventoryAsync(
        int medicineId,
        string scenarioId,
        CancellationToken cancellationToken = default
    )
    {
        InventoryValidator.ValidateScenario(scenarioId);

        var medicine = await FindMedicineAsync(
            medicineId,
            cancellationToken
        );

        var lots = await _context.InventoryLots
            .AsNoTracking()
            .Where(x =>
                x.MedicineId == medicineId &&
                x.ScenarioId == scenarioId
            )
            .OrderBy(x => x.ExpiryDate)
            .ThenBy(x => x.LotId)
            .ToListAsync(cancellationToken);

        long totalQuantity = lots.Sum(
            x => (long)x.Quantity
        );

        if (totalQuantity > int.MaxValue)
        {
            throw new InvalidOperationException(
                "Total inventory quantity is too large."
            );
        }

        return new InventorySummaryResponseDto
        {
            MedicineId = medicine.Id,
            SkuId = medicine.SkuId,
            ScenarioId = scenarioId,

            IsReferenceProduct =
                medicine.IsReferenceProduct,

            TotalQuantity = (int)totalQuantity,
            LotCount = lots.Count,

            Lots = lots
                .Select(x => ToResponseDto(
                    x,
                    medicine.SkuId
                ))
                .ToList()
        };
    }

    // Belirli bir lotun bilgilerini getirir.
    public async Task<InventoryLotResponseDto> GetLotAsync(
        int medicineId,
        int lotId,
        CancellationToken cancellationToken = default
    )
    {
        var medicine = await FindMedicineAsync(
            medicineId,
            cancellationToken
        );

        var lot = await _context.InventoryLots
            .AsNoTracking()
            .SingleOrDefaultAsync(
                x =>
                    x.Id == lotId &&
                    x.MedicineId == medicineId,
                cancellationToken
            );

        if (lot is null)
        {
            throw new KeyNotFoundException(
                "Inventory lot was not found."
            );
        }

        return ToResponseDto(
            lot,
            medicine.SkuId
        );
    }

    // Kullanıcı ürününe yeni başlangıç lotu ekler.
    public async Task<InventoryLotResponseDto> CreateLotAsync(
        int medicineId,
        InventoryLotRequestDto request,
        CancellationToken cancellationToken = default
    )
    {
        var medicine = await FindMedicineAsync(
            medicineId,
            cancellationToken
        );

        EnsureEditable(medicine);

        InventoryValidator.Validate(request);

        await EnsureUniqueLotAsync(
            medicineId,
            request.ScenarioId,
            request.LotId.Trim(),
            null,
            cancellationToken
        );

        await EnsureQuantityCapacityAsync(
            medicineId,
            request.ScenarioId,
            request.Quantity,
            null,
            cancellationToken
        );

        var lot = new InventoryLot
        {
            MedicineId = medicineId
        };

        ApplyRequest(lot, request);

        _context.InventoryLots.Add(lot);

        await _context.SaveChangesAsync(
            cancellationToken
        );

        return ToResponseDto(
            lot,
            medicine.SkuId
        );
    }

    // Kullanıcı ürününe ait lotu günceller.
    public async Task<InventoryLotResponseDto> UpdateLotAsync(
        int medicineId,
        int lotId,
        InventoryLotRequestDto request,
        CancellationToken cancellationToken = default
    )
    {
        var medicine = await FindMedicineAsync(
            medicineId,
            cancellationToken
        );

        EnsureEditable(medicine);

        var lot = await FindLotAsync(
            medicineId,
            lotId,
            cancellationToken
        );

        InventoryValidator.Validate(request);

        await EnsureUniqueLotAsync(
            medicineId,
            request.ScenarioId,
            request.LotId.Trim(),
            lotId,
            cancellationToken
        );

        await EnsureQuantityCapacityAsync(
            medicineId,
            request.ScenarioId,
            request.Quantity,
            lotId,
            cancellationToken
        );

        ApplyRequest(lot, request);

        await _context.SaveChangesAsync(
            cancellationToken
        );

        return ToResponseDto(
            lot,
            medicine.SkuId
        );
    }

    // Kullanıcı ürününe ait lotu siler.
    public async Task DeleteLotAsync(
        int medicineId,
        int lotId,
        CancellationToken cancellationToken = default
    )
    {
        var medicine = await FindMedicineAsync(
            medicineId,
            cancellationToken
        );

        EnsureEditable(medicine);

        var lot = await FindLotAsync(
            medicineId,
            lotId,
            cancellationToken
        );

        _context.InventoryLots.Remove(lot);

        await _context.SaveChangesAsync(
            cancellationToken
        );
    }

    // Aktif ürün kaydının varlığını kontrol eder.
    private async Task<Medicine> FindMedicineAsync(
        int medicineId,
        CancellationToken cancellationToken
    )
    {
        var medicine = await _context.Medicines
            .AsNoTracking()
            .SingleOrDefaultAsync(
                x => x.Id == medicineId && !x.IsDeleted,
                cancellationToken
            );

        return medicine
            ?? throw new KeyNotFoundException(
                "Ürün bulunamadı veya silinmiş."
            );
    }

    // Belirtilen ürüne ait lot kaydını getirir.
    private async Task<InventoryLot> FindLotAsync(
        int medicineId,
        int lotId,
        CancellationToken cancellationToken
    )
    {
        var lot = await _context.InventoryLots
            .SingleOrDefaultAsync(
                x =>
                    x.Id == lotId &&
                    x.MedicineId == medicineId,
                cancellationToken
            );

        return lot
            ?? throw new KeyNotFoundException(
                "Inventory lot was not found."
            );
    }

    // Referans ürünlerin başlangıç stoklarını korur.
    private static void EnsureEditable(
        Medicine medicine
    )
    {
        if (medicine.IsReferenceProduct)
        {
            throw new InvalidOperationException(
                "Reference inventory cannot be modified."
            );
        }
    }

    // Aynı ürün ve senaryoda lot tekrarını engeller.
    private async Task EnsureUniqueLotAsync(
        int medicineId,
        string scenarioId,
        string lotId,
        int? excludedId,
        CancellationToken cancellationToken
    )
    {
        var query = _context.InventoryLots
            .Where(x =>
                x.MedicineId == medicineId &&
                x.ScenarioId == scenarioId &&
                x.LotId == lotId
            );

        // Güncellenen lotun kendisini kontrol dışında bırakır.
        if (excludedId.HasValue)
        {
            query = query.Where(
                x => x.Id != excludedId.Value
            );
        }

        bool exists = await query.AnyAsync(
            cancellationToken
        );

        if (exists)
        {
            throw new InvalidOperationException(
                "A lot with this identifier already exists " +
                "for the selected medicine and scenario."
            );
        }
    }

    // Toplam stok miktarında sayısal taşmayı önler.
    private async Task EnsureQuantityCapacityAsync(
        int medicineId,
        string scenarioId,
        int newQuantity,
        int? excludedId,
        CancellationToken cancellationToken
    )
    {
        var query = _context.InventoryLots
            .Where(x =>
                x.MedicineId == medicineId &&
                x.ScenarioId == scenarioId
            );

        if (excludedId.HasValue)
        {
            query = query.Where(
                x => x.Id != excludedId.Value
            );
        }

        long existingQuantity = await query.SumAsync(
            x => (long)x.Quantity,
            cancellationToken
        );

        if (existingQuantity + newQuantity > int.MaxValue)
        {
            throw new ArgumentException(
                "Total inventory quantity is too large."
            );
        }
    }

    // Kullanıcı girdilerini lot modeline aktarır.
    private static void ApplyRequest(
        InventoryLot lot,
        InventoryLotRequestDto request
    )
    {
        lot.ScenarioId = request.ScenarioId;

        lot.LotId = request.LotId.Trim();

        lot.Quantity = request.Quantity;

        lot.ArrivalDate = request.ArrivalDate!.Value;

        lot.ExpiryDate = request.ExpiryDate!.Value;
    }

    // Lot modelini API yanıtına dönüştürür.
    private static InventoryLotResponseDto ToResponseDto(
        InventoryLot lot,
        string skuId
    )
    {
        return new InventoryLotResponseDto
        {
            Id = lot.Id,
            MedicineId = lot.MedicineId,
            SkuId = skuId,
            ScenarioId = lot.ScenarioId,
            LotId = lot.LotId,
            Quantity = lot.Quantity,
            ArrivalDate = lot.ArrivalDate,
            ExpiryDate = lot.ExpiryDate
        };
    }
}