using System.ComponentModel.DataAnnotations;
using Tubitak.Api.DTOs;

namespace Tubitak.Api.Services;

internal static class MedicineValidator
{
    public static void Validate(
        MedicineRequestDto request
    )
    {
        ArgumentNullException.ThrowIfNull(request);

        // DTO üzerinde tanımlanan doğrulama kurallarını uygular.
        var context = new ValidationContext(request);

        Validator.ValidateObject(
            request,
            context,
            validateAllProperties: true
        );

        // Sayısal değerlerin NaN veya Infinity olmasını engeller.
        double[] numericValues =
        {
            request.MeanDailyDemand,
            request.K,
            request.SeasonalityAmplitude,
            request.UnitPurchaseCost,
            request.AnnualHoldingRate,
            request.FixedOrderCost,
            request.DisposalRate,
            request.StockoutPenaltyMultiplier
        };

        if (numericValues.Any(value => !double.IsFinite(value)))
        {
            throw new ArgumentException(
                "Numeric parameters must be finite."
            );
        }

        // Minimum stok hesabında kapasite taşmasını önler.
        double minimumStock =
            request.MeanDailyDemand * request.MinStockDays;

        if (!double.IsFinite(minimumStock) ||
            minimumStock > int.MaxValue)
        {
            throw new ArgumentException(
                "Minimum stock level is too large."
            );
        }

        // Karşılanamayan talep maliyetinin geçerliliğini kontrol eder.
        double stockoutCost =
            request.UnitPurchaseCost *
            request.StockoutPenaltyMultiplier;

        if (!double.IsFinite(stockoutCost))
        {
            throw new ArgumentException(
                "Stockout penalty cost is too large."
            );
        }
    }
}