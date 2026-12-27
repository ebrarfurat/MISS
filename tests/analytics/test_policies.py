import pandas as pd

from src.analytics.policies import (
    calculate_inventory_position,
    calculate_reorder_quantity,
    load_final_policy_parameters,
    create_simple_reorder_policy
)


def main():

    # 1. Stok pozisyonu testi
    inventory_df = pd.DataFrame({
        "quantity": [30, 50]
    })

    pending_orders_df = pd.DataFrame({
        "quantity": [40]
    })

    inventory_position = calculate_inventory_position(
        inventory_df,
        pending_orders_df
    )

    assert inventory_position == 120

    print("Inventory position: PASSED")

    # 2. Yeniden sipariş noktası altındaki stok
    assert calculate_reorder_quantity(
        inventory_position=60,
        reorder_point=70,
        target_stock_level=120
    ) == 60

    print("Reorder quantity: PASSED")

    # 3. Yeniden sipariş noktasına eşit stok
    assert calculate_reorder_quantity(
        inventory_position=70,
        reorder_point=70,
        target_stock_level=120
    ) == 0

    print("Reorder boundary: PASSED")

    # 4. Yeniden sipariş noktası üzerindeki stok
    assert calculate_reorder_quantity(
        inventory_position=90,
        reorder_point=70,
        target_stock_level=120
    ) == 0

    print("Above reorder point: PASSED")

    # 5. Sıfır stok durumu
    assert calculate_reorder_quantity(
        inventory_position=0,
        reorder_point=70,
        target_stock_level=120
    ) == 120

    print("Zero inventory: PASSED")

    # 6. Önceden belirlenen politika parametreleri
    policy_lookup = load_final_policy_parameters()

    assert len(policy_lookup) == 80

    assert policy_lookup.index.is_unique

    assert (
        policy_lookup["target_stock_level"]
        >= policy_lookup["reorder_point"]
    ).all()

    assert policy_lookup[
        "forecast_model"
    ].eq("ARIMA").all()

    print("Saved policy parameters: PASSED")

    # 7. Dört senaryo ve 20 ürün için politika kontrolü
    for scenario_id, sku_id in policy_lookup.index:

        policy = create_simple_reorder_policy(
            scenario_id,
            sku_id,
            policy_lookup
        )

        parameters = policy_lookup.loc[
            (scenario_id, sku_id)
        ]

        ordered_quantity = policy(
            scenario_id=scenario_id,
            replication_id=1,
            sku_id=sku_id,
            current_date=pd.Timestamp("2025-01-01"),
            inventory_df=inventory_df,
            pending_orders_df=pending_orders_df
        )

        reorder_point = int(
            parameters["reorder_point"]
        )

        target_stock_level = int(
            parameters["target_stock_level"]
        )

        expected_quantity = (
            target_stock_level - 120
            if 120 < reorder_point
            else 0
        )

        assert ordered_quantity == expected_quantity

    print("All 80 simple reorder policies: PASSED")

    print("\nALL POLICY TESTS PASSED.")


if __name__ == "__main__":
    main()