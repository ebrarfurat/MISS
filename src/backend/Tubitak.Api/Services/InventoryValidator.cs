using System.ComponentModel.DataAnnotations;
using Tubitak.Api.DTOs;

namespace Tubitak.Api.Services;

internal static class InventoryValidator
{
    public static void Validate(
        InventoryLotRequestDto request
    )
    {
        ArgumentNullException.ThrowIfNull(request);

        // DTO üzerindeki doğrulama kurallarını uygular.
        var context = new ValidationContext(request);

        Validator.ValidateObject(
            request,
            context,
            validateAllProperties: true
        );

        ValidateScenario(request.ScenarioId);

        // Lot kimliği boş olamaz.
        if (string.IsNullOrWhiteSpace(request.LotId))
        {
            throw new ArgumentException(
                "Lot identifier cannot be empty."
            );
        }

        // Stok miktarı negatif olamaz.
        if (request.Quantity < 0)
        {
            throw new ArgumentException(
                "Quantity cannot be negative."
            );
        }

        // Lot tarihleri belirtilmiş olmalıdır.
        if (!request.ArrivalDate.HasValue ||
            !request.ExpiryDate.HasValue)
        {
            throw new ArgumentException(
                "Arrival and expiry dates are required."
            );
        }

        // Miat tarihi, stoğa giriş tarihinden önce olamaz.
        if (request.ExpiryDate.Value <
            request.ArrivalDate.Value)
        {
            throw new ArgumentException(
                "Expiry date cannot precede arrival date."
            );
        }
    }

    // Geçerli deney senaryolarını kontrol eder.
    public static void ValidateScenario(
        string scenarioId
    )
    {
        if (scenarioId is not ("S1" or "S2" or "S3" or "S4"))
        {
            throw new ArgumentException(
                "Invalid scenario identifier."
            );
        }
    }
}