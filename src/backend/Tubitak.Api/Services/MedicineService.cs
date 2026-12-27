using Microsoft.EntityFrameworkCore;
using Tubitak.Api.Data;
using Tubitak.Api.DTOs;
using Tubitak.Api.Interfaces;
using Tubitak.Api.Models;

namespace Tubitak.Api.Services;

public sealed class MedicineService : IMedicineService
{
    private readonly AppDbContext _context;

    public MedicineService(AppDbContext context)
    {
        _context = context;
    }

    // Yalnızca aktif ürünleri listeler.
    public async Task<List<MedicineResponseDto>> GetAllAsync(
        CancellationToken cancellationToken = default
    )
    {
        var medicines = await _context.Medicines
            .AsNoTracking()
            .Where(x => !x.IsDeleted)
            .OrderByDescending(x => x.IsReferenceProduct)
            .ThenBy(x => x.SkuId)
            .ToListAsync(cancellationToken);

        return medicines
            .Select(ToResponseDto)
            .ToList();
    }

    // Kimliği verilen aktif ürünü getirir.
    public async Task<MedicineResponseDto> GetByIdAsync(
        int id,
        CancellationToken cancellationToken = default
    )
    {
        var medicine = await _context.Medicines
            .AsNoTracking()
            .SingleOrDefaultAsync(
                x => x.Id == id && !x.IsDeleted,
                cancellationToken
            );

        if (medicine is null)
        {
            throw new KeyNotFoundException(
                "Ürün bulunamadı veya silinmiş."
            );
        }

        return ToResponseDto(medicine);
    }

    // Yeni kullanıcı ürünü oluşturur.
    public async Task<MedicineResponseDto> CreateAsync(
        MedicineRequestDto request,
        CancellationToken cancellationToken = default
    )
    {
        MedicineValidator.Validate(request);

        var medicine = new Medicine
        {
            SkuId = GenerateSkuId(),
            IsReferenceProduct = false,
            IsDeleted = false,
            CreatedAtUtc = DateTime.UtcNow
        };

        ApplyRequest(medicine, request);

        _context.Medicines.Add(medicine);

        await _context.SaveChangesAsync(cancellationToken);

        return ToResponseDto(medicine);
    }

    // Aktif kullanıcı ürününün parametrelerini günceller.
    public async Task<MedicineResponseDto> UpdateAsync(
        int id,
        MedicineRequestDto request,
        CancellationToken cancellationToken = default
    )
    {
        var medicine = await FindMedicineAsync(
            id,
            cancellationToken
        );

        EnsureEditable(medicine);

        MedicineValidator.Validate(request);

        ApplyRequest(medicine, request);

        await _context.SaveChangesAsync(cancellationToken);

        return ToResponseDto(medicine);
    }

    // Ürünü fiziksel olarak silmeden pasif hale getirir.
    public async Task DeleteAsync(
        int id,
        CancellationToken cancellationToken = default
    )
    {
        var medicine = await FindMedicineAsync(
            id,
            cancellationToken
        );

        EnsureEditable(medicine);

        // Geçmiş analiz ve stok kayıtlarını korur.
        medicine.IsDeleted = true;

        await _context.SaveChangesAsync(cancellationToken);
    }

    // Veritabanından aktif ürün kaydını getirir.
    private async Task<Medicine> FindMedicineAsync(
        int id,
        CancellationToken cancellationToken
    )
    {
        var medicine = await _context.Medicines
            .SingleOrDefaultAsync(
                x => x.Id == id && !x.IsDeleted,
                cancellationToken
            );

        return medicine
            ?? throw new KeyNotFoundException(
                "Ürün bulunamadı veya silinmiş."
            );
    }

    // Referans ürünlerin değiştirilmesini engeller.
    private static void EnsureEditable(Medicine medicine)
    {
        if (medicine.IsReferenceProduct)
        {
            throw new InvalidOperationException(
                "Örnek ürünler düzenlenemez veya silinemez."
            );
        }
    }

    // Kullanıcı ürünleri için benzersiz ürün kodu üretir.
    private static string GenerateSkuId()
    {
        return $"USR_{Guid.NewGuid():N}";
    }

    // Kullanıcı girdilerini ürün modeline aktarır.
    private static void ApplyRequest(
        Medicine medicine,
        MedicineRequestDto request
    )
    {
        medicine.Name = request.Name.Trim();

        medicine.DemandProfile =
            request.DemandProfile.Trim();

        medicine.MeanDailyDemand =
            request.MeanDailyDemand;

        medicine.K = request.K;

        medicine.SeasonalityAmplitude =
            request.SeasonalityAmplitude;

        medicine.NominalLeadTime =
            request.NominalLeadTime;

        medicine.ShelfLifeClass =
            request.ShelfLifeClass.Trim();

        medicine.ShelfLifeDays =
            request.ShelfLifeDays;

        medicine.CostClass =
            request.CostClass.Trim();

        medicine.UnitPurchaseCost =
            request.UnitPurchaseCost;

        medicine.AnnualHoldingRate =
            request.AnnualHoldingRate;

        medicine.FixedOrderCost =
            request.FixedOrderCost;

        medicine.DisposalRate =
            request.DisposalRate;

        medicine.Criticality =
            request.Criticality.Trim();

        medicine.StockoutPenaltyMultiplier =
            request.StockoutPenaltyMultiplier;

        medicine.MinStockDays =
            request.MinStockDays;
    }

    // Veritabanı modelini API yanıtına dönüştürür.
    private static MedicineResponseDto ToResponseDto(
        Medicine medicine
    )
    {
        return new MedicineResponseDto
        {
            Id = medicine.Id,
            SkuId = medicine.SkuId,
            Name = medicine.Name,

            DemandProfile = medicine.DemandProfile,
            MeanDailyDemand = medicine.MeanDailyDemand,
            K = medicine.K,

            SeasonalityAmplitude =
                medicine.SeasonalityAmplitude,

            NominalLeadTime = medicine.NominalLeadTime,
            ShelfLifeClass = medicine.ShelfLifeClass,
            ShelfLifeDays = medicine.ShelfLifeDays,

            CostClass = medicine.CostClass,
            UnitPurchaseCost = medicine.UnitPurchaseCost,
            AnnualHoldingRate = medicine.AnnualHoldingRate,
            FixedOrderCost = medicine.FixedOrderCost,
            DisposalRate = medicine.DisposalRate,

            Criticality = medicine.Criticality,

            StockoutPenaltyMultiplier =
                medicine.StockoutPenaltyMultiplier,

            MinStockDays = medicine.MinStockDays,

            IsReferenceProduct =
                medicine.IsReferenceProduct,

            CreatedAtUtc = medicine.CreatedAtUtc
        };
    }
}