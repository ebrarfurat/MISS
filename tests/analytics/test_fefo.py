import pandas as pd

from src.analytics.fefo import (
    sort_lots_fefo,
    remove_expired_lots,
    consume_fefo
)


def main():

    # Mevcut iki lotlu FEFO pilot deneyi
    pilot_lots_df = pd.DataFrame({
        "sku_id": ["SKU_01", "SKU_01"],
        "lot_id": ["LOT01", "LOT02"],
        "quantity": [30, 50],
        "arrival_date": pd.to_datetime([
            "2025-01-01",
            "2025-01-01"
        ]),
        "expiry_date": pd.to_datetime([
            "2025-01-05",
            "2025-01-20"
        ])
    })

    # 1. FEFO sıralama testi
    reversed_df = pilot_lots_df.iloc[::-1]

    sorted_df = sort_lots_fefo(reversed_df)

    assert sorted_df["lot_id"].tolist() == [
        "LOT01", "LOT02"
    ]

    print("FEFO sorting: PASSED")

    # 2. Miat sınırı testi
    active_df, expired_quantity = (
        remove_expired_lots(
            pilot_lots_df,
            "2025-01-05"
        )
    )

    assert expired_quantity == 0
    assert active_df["quantity"].sum() == 80

    print("Expiry boundary: PASSED")

    # 3. Miadı geçmiş ürün testi
    active_df, expired_quantity = (
        remove_expired_lots(
            pilot_lots_df,
            "2025-01-06"
        )
    )

    assert expired_quantity == 30
    assert active_df["quantity"].sum() == 50

    print("Expired inventory: PASSED")

    # 4. Dört günlük pilot deney
    dates = pd.date_range(
        "2025-01-04",
        "2025-01-07",
        freq="D"
    )

    daily_demands = [10, 5, 20, 40]

    inventory_df = pilot_lots_df.copy()

    records = []

    for current_date, demand in zip(
        dates, daily_demands
    ):

        initial_quantity = int(
            inventory_df["quantity"].sum()
        )

        (
            inventory_df,
            fulfilled_demand,
            unmet_demand,
            expired_quantity

        ) = consume_fefo(
            inventory_df,
            demand,
            current_date
        )

        remaining_quantity = int(
            inventory_df["quantity"].sum()
        )

        assert (
            initial_quantity
            ==
            fulfilled_demand
            + expired_quantity
            + remaining_quantity
        )

        assert (
            demand
            ==
            fulfilled_demand + unmet_demand
        )

        records.append({
            "date": current_date,
            "initial_inventory": initial_quantity,
            "daily_demand": demand,
            "fulfilled_demand": fulfilled_demand,
            "unmet_demand": unmet_demand,
            "expired_quantity": expired_quantity,
            "remaining_inventory": remaining_quantity
        })

    results_df = pd.DataFrame(records)

    # Önceki pilot deneyle karşılaştırma
    assert results_df[
        "initial_inventory"
    ].tolist() == [80, 70, 65, 30]

    assert results_df[
        "fulfilled_demand"
    ].tolist() == [10, 5, 20, 30]

    assert results_df[
        "unmet_demand"
    ].tolist() == [0, 0, 0, 10]

    assert results_df[
        "expired_quantity"
    ].tolist() == [0, 0, 15, 0]

    assert results_df[
        "remaining_inventory"
    ].tolist() == [70, 65, 30, 0]

    # Orijinal başlangıç verisi değiştirilmemeli.
    assert pilot_lots_df[
        "quantity"
    ].tolist() == [30, 50]

    print("\nFour-day FEFO pilot: PASSED")
    print(results_df.to_string(index=False))

    print(
        "\nALL FEFO REGRESSION TESTS PASSED."
    )


if __name__ == "__main__":
    main()