import json
from urllib.request import Request, urlopen

BASE_URL = "http://localhost:5080/api"


# API isteklerini gerçekleştirir.
def request(method, path, payload=None):

    data = (
        json.dumps(payload).encode("utf-8")
        if payload is not None
        else None
    )

    req = Request(
        f"{BASE_URL}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method=method
    )

    with urlopen(req, timeout=660) as response:
        content = response.read()

        return json.loads(content) if content else None


medicine_id = None
lot_id = None

try:

    # Geçici kullanıcı ürünü oluşturur.
    product = request("POST", "/medicines", {
        "name": "Custom Analysis Test",
        "demandProfile": "regular",
        "meanDailyDemand": 10,
        "k": 50,
        "seasonalityAmplitude": 0,
        "nominalLeadTime": 2,
        "shelfLifeClass": "short",
        "shelfLifeDays": 91,
        "costClass": "low",
        "unitPurchaseCost": 16.65,
        "annualHoldingRate": 0.1805,
        "fixedOrderCost": 151.84,
        "disposalRate": 0.0408,
        "criticality": "important",
        "stockoutPenaltyMultiplier": 5,
        "minStockDays": 7
    })

    medicine_id = product["id"]
    sku_id = product["skuId"]

    assert sku_id.startswith("USR_")

    print("Product creation: PASSED")
    print("SKU:", sku_id)

    # Başlangıç stok lotunu oluşturur.
    lot = request(
        "POST",
        f"/medicines/{medicine_id}/lots",
        {
            "scenarioId": "S1",
            "lotId": "CUSTOM_INIT",
            "quantity": 70,
            "arrivalDate": "2025-01-01",
            "expiryDate": "2025-04-01"
        }
    )

    lot_id = lot["id"]

    print("Inventory creation: PASSED")

    # Python analitik motorunu API üzerinden çalıştırır.
    print("Running custom analysis...")

    result = request("POST", "/analysis/run", {
        "scenarioId": "S1",
        "skuId": sku_id,
        "replicationId": 1,
        "simulationDays": 14
    })

    assert result["success"] is True
    assert result["analysis_mode"] == "custom"
    assert result["simple_reorder_calibration"] is not None
    assert len(result["forecast"]) == 14

    assert len(
        result["simple_reorder"]["daily_results"]
    ) == 14

    assert len(
        result["weekly_mip"]["daily_results"]
    ) == 14

    print("Custom analysis: PASSED")

    print(
        "Cost reduction:",
        result["comparison"]["cost_reduction_pct"]
    )

    print("Forecast: PASSED")
    print("Simple Reorder: PASSED")
    print("Weekly MIP: PASSED")

finally:

    # Geçici test kayıtlarını temizler.
    if medicine_id is not None:

        if lot_id is not None:

            request(
                "DELETE",
                f"/medicines/{medicine_id}/lots/{lot_id}"
            )

        request(
            "DELETE",
            f"/medicines/{medicine_id}"
        )

        print("Test data cleanup: PASSED")


print("ALL CUSTOM ANALYSIS API TESTS PASSED.")