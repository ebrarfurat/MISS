import json
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError


BASE_URL = "http://localhost:5080"


def send_request(method, path, payload=None):
    """API'ye HTTP isteği gönderir."""

    data = None

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")

    request = Request(
        url=BASE_URL + path,
        data=data,
        method=method,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
    )

    try:
        with urlopen(request, timeout=30) as response:
            content = response.read().decode("utf-8")

            return (
                response.status,
                json.loads(content) if content else None
            )

    except HTTPError as error:
        content = error.read().decode("utf-8")

        try:
            body = json.loads(content) if content else None

        except json.JSONDecodeError:
            body = content

        return error.code, body


def create_medicine_payload():
    """Geçici test ürünü için örnek parametreler."""

    return {
        "name": "API Test Medicine",
        "demandProfile": "regular",
        "meanDailyDemand": 10.0,
        "k": 50.0,
        "seasonalityAmplitude": 0.0,
        "nominalLeadTime": 2,
        "shelfLifeClass": "short",
        "shelfLifeDays": 91,
        "costClass": "low",
        "unitPurchaseCost": 16.65,
        "annualHoldingRate": 0.1805,
        "fixedOrderCost": 151.84,
        "disposalRate": 0.0408,
        "criticality": "important",
        "stockoutPenaltyMultiplier": 5.0,
        "minStockDays": 7
    }


def create_lot_payload(
    scenario_id="S1",
    lot_id="API_TEST_LOT",
    quantity=70
):
    """Geçici başlangıç stok lotu oluşturur."""

    return {
        "scenarioId": scenario_id,
        "lotId": lot_id,
        "quantity": quantity,
        "arrivalDate": "2025-01-01",
        "expiryDate": "2025-04-01"
    }


class ProductInventoryApiTests(unittest.TestCase):

    def setUp(self):

        # Yalnızca test sırasında oluşturulan kayıtları takip eder.
        self.created_medicine_ids = []
        self.created_lots = []

    def tearDown(self):

        # Önce geçici lotları temizler.
        for medicine_id, lot_id in reversed(self.created_lots):

            status, body = send_request(
                "DELETE",
                f"/api/medicines/{medicine_id}/lots/{lot_id}"
            )

            if status not in (204, 404):
                self.fail(
                    f"Test lotu temizlenemedi: {body}"
                )

        # Daha sonra geçici ürünleri temizler.
        for medicine_id in reversed(self.created_medicine_ids):

            status, body = send_request(
                "DELETE",
                f"/api/medicines/{medicine_id}"
            )

            if status not in (204, 404):
                self.fail(
                    f"Test urunu temizlenemedi: {body}"
                )

    def create_test_medicine(self):

        status, body = send_request(
            "POST",
            "/api/medicines",
            create_medicine_payload()
        )

        self.assertEqual(status, 201, body)

        self.created_medicine_ids.append(body["id"])

        return body

    def create_test_lot(
        self,
        medicine_id,
        payload=None
    ):

        if payload is None:
            payload = create_lot_payload()

        status, body = send_request(
            "POST",
            f"/api/medicines/{medicine_id}/lots",
            payload
        )

        self.assertEqual(status, 201, body)

        self.created_lots.append(
            (medicine_id, body["id"])
        )

        return body

    # TEST 01: Yeni kullanıcı ürünü oluşturma
    def test_01_create_medicine(self):

        medicine = self.create_test_medicine()

        self.assertFalse(medicine["isReferenceProduct"])

        self.assertTrue(
            medicine["skuId"].startswith("USR_")
        )

        self.assertEqual(
            medicine["name"],
            "API Test Medicine"
        )

        self.assertEqual(
            medicine["meanDailyDemand"],
            10.0
        )

    # TEST 02: Kullanıcı ürününü getirme
    def test_02_get_medicine(self):

        medicine = self.create_test_medicine()

        status, body = send_request(
            "GET",
            f"/api/medicines/{medicine['id']}"
        )

        self.assertEqual(status, 200, body)
        self.assertEqual(body["id"], medicine["id"])

    # TEST 03: Kullanıcı ürününü güncelleme
    def test_03_update_medicine(self):

        medicine = self.create_test_medicine()

        payload = create_medicine_payload()

        payload["name"] = "Updated API Test Medicine"
        payload["meanDailyDemand"] = 15.0

        status, body = send_request(
            "PUT",
            f"/api/medicines/{medicine['id']}",
            payload
        )

        self.assertEqual(status, 200, body)

        self.assertEqual(
            body["name"],
            "Updated API Test Medicine"
        )

        self.assertEqual(body["meanDailyDemand"], 15.0)

        self.assertEqual(
            body["skuId"],
            medicine["skuId"]
        )

    # TEST 04: Kullanıcı ürününü silme
    def test_04_delete_medicine(self):

        medicine = self.create_test_medicine()

        path = f"/api/medicines/{medicine['id']}"

        status, body = send_request("DELETE", path)

        self.assertEqual(status, 204, body)

        status, body = send_request("GET", path)

        self.assertEqual(status, 404, body)

    # TEST 05: Geçersiz ürün parametresi
    def test_05_invalid_medicine_parameter(self):

        payload = create_medicine_payload()

        payload["meanDailyDemand"] = -10

        status, body = send_request(
            "POST",
            "/api/medicines",
            payload
        )

        self.assertEqual(status, 400, body)

    # TEST 06: Referans ürünü güncelleme koruması
    def test_06_reference_update_protection(self):

        status, before = send_request(
            "GET",
            "/api/medicines/1"
        )

        self.assertEqual(status, 200)
        self.assertTrue(before["isReferenceProduct"])

        status, body = send_request(
            "PUT",
            "/api/medicines/1",
            create_medicine_payload()
        )

        self.assertEqual(status, 409, body)

        status, after = send_request(
            "GET",
            "/api/medicines/1"
        )

        self.assertEqual(status, 200)
        self.assertEqual(before, after)

    # TEST 07: Referans ürünü silme koruması
    def test_07_reference_delete_protection(self):

        status, body = send_request(
            "DELETE",
            "/api/medicines/1"
        )

        self.assertEqual(status, 409, body)

    # TEST 08: Kullanıcı ürününe lot ekleme
    def test_08_create_inventory_lot(self):

        medicine = self.create_test_medicine()

        lot = self.create_test_lot(medicine["id"])

        self.assertEqual(lot["quantity"], 70)
        self.assertEqual(lot["scenarioId"], "S1")

        self.assertEqual(
            lot["expiryDate"],
            "2025-04-01"
        )

    # TEST 09: Stok toplamının doğrulanması
    def test_09_inventory_summary(self):

        medicine = self.create_test_medicine()
        medicine_id = medicine["id"]

        self.create_test_lot(
            medicine_id,
            create_lot_payload(
                lot_id="LOT_01",
                quantity=30
            )
        )

        self.create_test_lot(
            medicine_id,
            create_lot_payload(
                lot_id="LOT_02",
                quantity=50
            )
        )

        status, body = send_request(
            "GET",
            f"/api/medicines/{medicine_id}/lots?scenarioId=S1"
        )

        self.assertEqual(status, 200, body)
        self.assertEqual(body["totalQuantity"], 80)
        self.assertEqual(body["lotCount"], 2)

    # TEST 10: Lot güncelleme
    def test_10_update_inventory_lot(self):

        medicine = self.create_test_medicine()

        medicine_id = medicine["id"]

        lot = self.create_test_lot(medicine_id)

        payload = create_lot_payload(quantity=90)

        status, body = send_request(
            "PUT",
            f"/api/medicines/{medicine_id}/lots/{lot['id']}",
            payload
        )

        self.assertEqual(status, 200, body)
        self.assertEqual(body["quantity"], 90)

    # TEST 11: Lot silme
    def test_11_delete_inventory_lot(self):

        medicine = self.create_test_medicine()

        medicine_id = medicine["id"]

        lot = self.create_test_lot(medicine_id)

        path = (
            f"/api/medicines/{medicine_id}"
            f"/lots/{lot['id']}"
        )

        status, body = send_request("DELETE", path)

        self.assertEqual(status, 204, body)

        status, body = send_request("GET", path)

        self.assertEqual(status, 404, body)

    # TEST 12: Tekrarlanan lot kontrolü
    def test_12_duplicate_inventory_lot(self):

        medicine = self.create_test_medicine()

        medicine_id = medicine["id"]

        self.create_test_lot(medicine_id)

        status, body = send_request(
            "POST",
            f"/api/medicines/{medicine_id}/lots",
            create_lot_payload()
        )

        self.assertEqual(status, 409, body)

    # TEST 13: Geçersiz miat tarihi
    def test_13_invalid_expiry_date(self):

        medicine = self.create_test_medicine()

        payload = create_lot_payload()

        payload["expiryDate"] = "2024-12-31"

        status, body = send_request(
            "POST",
            f"/api/medicines/{medicine['id']}/lots",
            payload
        )

        self.assertEqual(status, 400, body)

    # TEST 14: Negatif stok miktarı
    def test_14_negative_inventory_quantity(self):

        medicine = self.create_test_medicine()

        payload = create_lot_payload(quantity=-5)

        status, body = send_request(
            "POST",
            f"/api/medicines/{medicine['id']}/lots",
            payload
        )

        self.assertEqual(status, 400, body)

    # TEST 15: Senaryoların bağımsız tutulması
    def test_15_scenario_separation(self):

        medicine = self.create_test_medicine()

        medicine_id = medicine["id"]

        self.create_test_lot(
            medicine_id,
            create_lot_payload(
                scenario_id="S1",
                quantity=70
            )
        )

        self.create_test_lot(
            medicine_id,
            create_lot_payload(
                scenario_id="S2",
                quantity=100
            )
        )

        for scenario_id, expected_quantity in (
            ("S1", 70),
            ("S2", 100)
        ):

            status, body = send_request(
                "GET",
                f"/api/medicines/{medicine_id}/lots"
                f"?scenarioId={scenario_id}"
            )

            self.assertEqual(status, 200, body)

            self.assertEqual(
                body["totalQuantity"],
                expected_quantity
            )

            self.assertEqual(body["lotCount"], 1)

    # TEST 16: Referans ürüne lot ekleme koruması
    def test_16_reference_lot_create_protection(self):

        status, body = send_request(
            "POST",
            "/api/medicines/1/lots",
            create_lot_payload()
        )

        self.assertEqual(status, 409, body)

    # TEST 17: Referans lot güncelleme koruması
    def test_17_reference_lot_update_protection(self):

        status, before = send_request(
            "GET",
            "/api/medicines/1/lots/1"
        )

        self.assertEqual(status, 200)

        status, body = send_request(
            "PUT",
            "/api/medicines/1/lots/1",
            create_lot_payload(quantity=999)
        )

        self.assertEqual(status, 409, body)

        status, after = send_request(
            "GET",
            "/api/medicines/1/lots/1"
        )

        self.assertEqual(status, 200)
        self.assertEqual(before, after)

    # TEST 18: Referans lot silme koruması
    def test_18_reference_lot_delete_protection(self):

        status, body = send_request(
            "DELETE",
            "/api/medicines/1/lots/1"
        )

        self.assertEqual(status, 409, body)

    # TEST 19: Lotu bulunan ürünü silme koruması
    def test_19_medicine_with_lots_delete_protection(self):

        medicine = self.create_test_medicine()

        self.create_test_lot(medicine["id"])

        status, body = send_request(
            "DELETE",
            f"/api/medicines/{medicine['id']}"
        )

        self.assertEqual(status, 409, body)

    # TEST 20: Referans kayıtların korunduğunu doğrulama
    def test_20_reference_data_integrity(self):

        status, body = send_request(
            "GET",
            "/api/medicines"
        )

        self.assertEqual(status, 200)

        references = [
            medicine for medicine in body
            if medicine["isReferenceProduct"]
        ]

        self.assertEqual(len(references), 20)

        self.assertEqual(
            {medicine["skuId"] for medicine in references},
            {f"SKU_{i:02d}" for i in range(1, 21)}
        )

        for medicine in references:

            for scenario_id in ("S1", "S2", "S3", "S4"):

                status, inventory = send_request(
                    "GET",
                    f"/api/medicines/{medicine['id']}/lots"
                    f"?scenarioId={scenario_id}"
                )

                self.assertEqual(status, 200)
                self.assertEqual(inventory["lotCount"], 1)

                self.assertTrue(
                    inventory["isReferenceProduct"]
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)