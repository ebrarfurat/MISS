import sqlite3
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd


# Proje ve dosya konumları
PROJECT_ROOT = Path(__file__).resolve().parents[1]

SKU_PATH = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "sku_parameters.csv"
)

INVENTORY_PATH = (
    PROJECT_ROOT
    / "results"
    / "inventory_simulation"
    / "initial_inventory.csv"
)

DATABASE_PATH = (
    PROJECT_ROOT
    / "src"
    / "backend"
    / "Tubitak.Api"
    / "tubitak.db"
)

EXPECTED_SKUS = {
    f"SKU_{i:02d}" for i in range(1, 21)
}

EXPECTED_SCENARIOS = {"S1", "S2", "S3", "S4"}


# CSV sütunlarını veritabanı alanlarıyla eşleştirir.
MEDICINE_FIELDS = {
    "sku_id": "SkuId",
    "demand_profile": "DemandProfile",
    "mean_daily_demand": "MeanDailyDemand",
    "k": "K",
    "seasonality_amplitude": "SeasonalityAmplitude",
    "nominal_lead_time": "NominalLeadTime",
    "shelf_life_class": "ShelfLifeClass",
    "shelf_life_days": "ShelfLifeDays",
    "cost_class": "CostClass",
    "unit_purchase_cost": "UnitPurchaseCost",
    "annual_holding_rate": "AnnualHoldingRate",
    "fixed_order_cost": "FixedOrderCost",
    "disposal_rate": "DisposalRate",
    "criticality": "Criticality",
    "stockout_penalty_multiplier":
        "StockoutPenaltyMultiplier",
    "min_stock_days": "MinStockDays"
}


def load_reference_data():
    """Mevcut bilimsel veri dosyalarını yükler."""

    sku_df = pd.read_csv(SKU_PATH)

    inventory_df = pd.read_csv(
        INVENTORY_PATH,
        parse_dates=["arrival_date", "expiry_date"]
    )

    return sku_df, inventory_df


def validate_reference_data(sku_df, inventory_df):
    """Aktarım öncesinde veri bütünlüğünü kontrol eder."""

    if len(sku_df) != 20:
        raise ValueError("Referans urun sayisi 20 olmali.")

    if len(inventory_df) != 80:
        raise ValueError("Baslangic lot sayisi 80 olmali.")

    if set(sku_df["sku_id"]) != EXPECTED_SKUS:
        raise ValueError("Referans urun kimlikleri gecersiz.")

    if sku_df["sku_id"].duplicated().any():
        raise ValueError("Tekrarlanan urun kimligi bulundu.")

    if set(inventory_df["scenario_id"]) != EXPECTED_SCENARIOS:
        raise ValueError("Senaryo kimlikleri gecersiz.")

    if not set(inventory_df["sku_id"]).issubset(EXPECTED_SKUS):
        raise ValueError("Bilinmeyen urune ait lot bulundu.")

    required_columns = list(MEDICINE_FIELDS.keys())

    if sku_df[required_columns].isna().any().any():
        raise ValueError("Urun parametrelerinde eksik veri var.")

    if inventory_df.isna().any().any():
        raise ValueError("Lot verilerinde eksik veri var.")

    # Her senaryoda 20 farklı referans ürün bulunmalı.
    for scenario_id, group in inventory_df.groupby("scenario_id"):

        if len(group) != 20 or set(group["sku_id"]) != EXPECTED_SKUS:
            raise ValueError(
                f"{scenario_id} icin lot dagilimi gecersiz."
            )

    # Aynı ürün, senaryo ve lot birleşimi tekrarlanamaz.
    duplicate_columns = [
        "scenario_id",
        "sku_id",
        "lot_id"
    ]

    if inventory_df.duplicated(duplicate_columns).any():
        raise ValueError("Tekrarlanan lot kaydi bulundu.")

    if (inventory_df["quantity"] < 0).any():
        raise ValueError("Negatif stok miktari bulundu.")

    if (inventory_df["quantity"] % 1 != 0).any():
        raise ValueError("Kesirli stok miktari bulundu.")

    if (
        inventory_df["expiry_date"]
        < inventory_df["arrival_date"]
    ).any():
        raise ValueError("Gecersiz lot tarihleri bulundu.")

    print("Kaynak veri kontrolleri basarili.")


def import_medicines(connection, sku_df):
    """Referans ürünleri veritabanına ekler."""

    columns = list(MEDICINE_FIELDS.values())

    columns.extend([
        "Name",
        "IsReferenceProduct",
        "CreatedAtUtc"
    ])

    placeholders = ", ".join(["?"] * len(columns))

    column_names = ", ".join(columns)

    insert_sql = f"""
        INSERT INTO Medicines ({column_names})
        VALUES ({placeholders})
        ON CONFLICT(SkuId) DO NOTHING
    """

    # Mevcut kullanıcı ürünlerinin üzerine yazılmasını önler.
    existing_products = connection.execute("""
        SELECT SkuId, IsReferenceProduct
        FROM Medicines
    """).fetchall()

    for sku_id, is_reference in existing_products:
        if sku_id in EXPECTED_SKUS and not is_reference:
            raise ValueError(
                f"Urun kimligi cakismasi: {sku_id}"
            )

    created_at = datetime.now(timezone.utc).isoformat()

    for row in sku_df.to_dict("records"):

        values = [
            row[field]
            for field in MEDICINE_FIELDS
        ]

        values.extend([
            row["sku_id"],
            1,
            created_at
        ])

        connection.execute(insert_sql, values)

    # Ürün kimlikleriyle veritabanı ID değerlerini eşleştirir.
    medicine_lookup = dict(
        connection.execute("""
            SELECT SkuId, Id
            FROM Medicines
            WHERE IsReferenceProduct = 1
        """).fetchall()
    )

    if set(medicine_lookup) != EXPECTED_SKUS:
        raise ValueError(
            "Referans urun kayitlari beklenen kapsamla uyusmuyor."
        )

    print("Referans urun aktarimi basarili.")

    return medicine_lookup


def import_inventory_lots(
    connection,
    inventory_df,
    medicine_lookup
):
    """Başlangıç stoklarını senaryo bazında aktarır."""

    insert_sql = """
        INSERT INTO InventoryLots (
            MedicineId,
            ScenarioId,
            LotId,
            Quantity,
            ArrivalDate,
            ExpiryDate
        )
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(
            MedicineId,
            ScenarioId,
            LotId
        ) DO NOTHING
    """

    for row in inventory_df.to_dict("records"):

        values = (
            medicine_lookup[row["sku_id"]],
            row["scenario_id"],
            row["lot_id"],
            int(row["quantity"]),
            row["arrival_date"].date().isoformat(),
            row["expiry_date"].date().isoformat()
        )

        connection.execute(insert_sql, values)

    print("Baslangic lot aktarimi basarili.")


def verify_import(connection, sku_df, inventory_df):
    """Aktarılan değerleri kaynak CSV dosyalarıyla karşılaştırır."""

    database_columns = ", ".join(
        MEDICINE_FIELDS.values()
    )

    database_skus = pd.read_sql_query(
        f"""
        SELECT {database_columns}
        FROM Medicines
        WHERE IsReferenceProduct = 1
        ORDER BY SkuId
        """,
        connection
    )

    database_skus = database_skus.rename(
        columns={
            value: key
            for key, value in MEDICINE_FIELDS.items()
        }
    )

    expected_skus = (
        sku_df[list(MEDICINE_FIELDS.keys())]
        .sort_values("sku_id")
        .reset_index(drop=True)
    )

    pd.testing.assert_frame_equal(
        expected_skus,
        database_skus,
        check_dtype=False,
        check_exact=True
    )

    database_lots = pd.read_sql_query("""
        SELECT
            l.ScenarioId AS scenario_id,
            m.SkuId AS sku_id,
            l.LotId AS lot_id,
            l.Quantity AS quantity,
            l.ArrivalDate AS arrival_date,
            l.ExpiryDate AS expiry_date
        FROM InventoryLots AS l
        INNER JOIN Medicines AS m
            ON m.Id = l.MedicineId
        WHERE m.IsReferenceProduct = 1
    """, connection)

    sort_columns = [
        "scenario_id",
        "sku_id",
        "lot_id"
    ]

    expected_lots = inventory_df.copy()

    for column in ["arrival_date", "expiry_date"]:

        expected_lots[column] = (
            expected_lots[column].dt.strftime("%Y-%m-%d")
        )

    expected_lots = (
        expected_lots[database_lots.columns]
        .sort_values(sort_columns)
        .reset_index(drop=True)
    )

    database_lots = (
        database_lots
        .sort_values(sort_columns)
        .reset_index(drop=True)
    )

    pd.testing.assert_frame_equal(
        expected_lots,
        database_lots,
        check_dtype=False,
        check_exact=True
    )

    # Yabancı anahtar bütünlüğünü kontrol eder.
    foreign_key_errors = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    if foreign_key_errors:
        raise ValueError(
            f"Yabanci anahtar hatalari: {foreign_key_errors}"
        )

    print("CSV ve veritabani degerleri birebir uyumlu.")
    print("Yabanci anahtar kontrolu basarili.")


def print_summary(connection):
    """Aktarım sonucunu gösterir."""

    medicine_count = connection.execute("""
        SELECT COUNT(*)
        FROM Medicines
        WHERE IsReferenceProduct = 1
    """).fetchone()[0]

    lot_counts = connection.execute("""
        SELECT l.ScenarioId, COUNT(*)
        FROM InventoryLots AS l
        INNER JOIN Medicines AS m
            ON m.Id = l.MedicineId
        WHERE m.IsReferenceProduct = 1
        GROUP BY l.ScenarioId
        ORDER BY l.ScenarioId
    """).fetchall()

    print("\n--- AKTARIM OZETI ---")

    print("Referans urun sayisi:", medicine_count)

    print("Senaryo bazinda lot sayilari:")

    for scenario_id, count in lot_counts:
        print(f"  {scenario_id}: {count}")

    print(
        "Toplam referans lot sayisi:",
        sum(count for _, count in lot_counts)
    )


def main():

    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(
            f"Veritabani bulunamadi: {DATABASE_PATH}"
        )

    sku_df, inventory_df = load_reference_data()

    validate_reference_data(sku_df, inventory_df)

    connection = sqlite3.connect(
        DATABASE_PATH.as_uri() + "?mode=rw",
        uri=True
    )

    try:

        connection.execute("PRAGMA foreign_keys = ON")

        # Aktarım işlemlerini tek transaction içinde gerçekleştirir.
        connection.execute("BEGIN")

        medicine_lookup = import_medicines(
            connection,
            sku_df
        )

        import_inventory_lots(
            connection,
            inventory_df,
            medicine_lookup
        )

        verify_import(
            connection,
            sku_df,
            inventory_df
        )

        connection.commit()

        print_summary(connection)

        print("\nAktarim basariyla tamamlandi.")

    except Exception:

        connection.rollback()

        print(
            "Aktarim basarisiz. "
            "Onaylanmamis degisiklikler geri alindi."
        )

        raise

    finally:

        connection.close()


if __name__ == "__main__":
    main()