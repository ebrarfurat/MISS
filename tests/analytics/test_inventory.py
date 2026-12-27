import numpy as np
import pandas as pd

from src.analytics.data_generation import (
    load_sku_parameters,
    generate_scenario_parameters,
    generate_scenario_lead_times
)

from src.analytics.inventory import (
    InventoryContext,
    create_empty_pending_orders,
    create_order,
    add_pending_order,
    split_pending_orders,
    convert_orders_to_lots,
    calculate_min_stock_shortfall_cost,
    calculate_daily_inventory_cost,
    process_daily_inventory,
    get_pending_order_information,
    process_daily_order_and_cost
)


def main():

    scenario_id = "S1"
    sku_id = "SKU_01"
    replication_id = 1
    penalty_multiplier = 10.0

    sku_df = load_sku_parameters()

    scenario_df = generate_scenario_parameters(
        sku_df,
        scenario_id
    )

    lead_times_df = generate_scenario_lead_times(
        sku_df,
        scenario_id,
        replication_id
    )

    context = InventoryContext(
        scenario_df,
        lead_times_df
    )

    params = context.cost_lookup.loc[
        (scenario_id, sku_id)
    ]

    print("Inventory context: PASSED")

    # 1. Sipariş oluşturma
    order_date = pd.Timestamp("2025-01-01")

    pending_df = create_empty_pending_orders()

    assert pending_df.empty

    order = create_order(
        scenario_id,
        replication_id,
        sku_id,
        "TEST_ORDER",
        order_date,
        20,
        context
    )

    expected_lead_time = int(
        lead_times_df.loc[
            (lead_times_df["sku_id"] == sku_id)
            & (
                lead_times_df["order_date"]
                == order_date
            ),
            "actual_lead_time"
        ].iloc[0]
    )

    assert order["arrival_date"] == (
        order_date
        + pd.Timedelta(days=expected_lead_time)
    )

    pending_df = add_pending_order(
        pending_df,
        order
    )

    assert pending_df["quantity"].sum() == 20

    print("Order creation: PASSED")

    # 2. Gelecekteki teslimat bilgisinin gizlenmesi
    visible_df = get_pending_order_information(
        pending_df
    )

    assert "arrival_date" not in visible_df.columns

    print("Future lead time leakage check: PASSED")

    # 3. Teslimat zamanı kontrolü
    arrived_df, remaining_df = split_pending_orders(
        pending_df,
        order["arrival_date"] - pd.Timedelta(days=1)
    )

    assert arrived_df.empty
    assert remaining_df["quantity"].sum() == 20

    arrived_df, remaining_df = split_pending_orders(
        pending_df,
        order["arrival_date"]
    )

    assert arrived_df["quantity"].sum() == 20
    assert remaining_df.empty

    print("Delivery timing: PASSED")

    # 4. Teslim edilen siparişin lota dönüşmesi
    lots_df = convert_orders_to_lots(
        arrived_df,
        scenario_id,
        context
    )

    expected_expiry = (
        order["arrival_date"]
        + pd.Timedelta(
            days=int(params["shelf_life_days"]) - 1
        )
    )

    assert lots_df.iloc[0]["expiry_date"] == (
        expected_expiry
    )

    assert lots_df["quantity"].sum() == 20

    print("Lot creation and expiry date: PASSED")

    # 5. Minimum stok cezası
    shortfall, shortfall_cost = (
        calculate_min_stock_shortfall_cost(
            remaining_inventory=2,
            min_stock_level=5,
            daily_holding_cost=0.5,
            penalty_multiplier=10
        )
    )

    assert shortfall == 3
    assert shortfall_cost == 15.0

    print("Minimum stock penalty: PASSED")

    # 6. Altı maliyet bileşeni
    costs = calculate_daily_inventory_cost(
        scenario_id=scenario_id,
        sku_id=sku_id,
        ordered_quantity=20,
        remaining_inventory=2,
        unmet_demand=3,
        expired_quantity=4,
        penalty_multiplier=penalty_multiplier,
        context=context
    )

    expected_shortfall = max(
        0,
        params["min_stock_level"] - 2
    )

    expected_costs = {
        "purchase_cost":
            20 * params["unit_purchase_cost"],

        "fixed_order_cost":
            params["fixed_order_cost"],

        "holding_cost":
            2 * params["daily_holding_cost"],

        "stockout_cost":
            3 * params["stockout_penalty_cost"],

        "disposal_cost":
            4 * params["disposal_cost"],

        "min_stock_shortfall_cost":
            expected_shortfall
            * params["daily_holding_cost"]
            * penalty_multiplier
    }

    for key, expected_value in expected_costs.items():

        assert np.isclose(
            costs[key],
            expected_value
        )

    assert np.isclose(
        costs["total_cost"],
        sum(expected_costs.values())
    )

    assert np.isclose(
        costs["expiry_loss_cost"],
        4 * params["expiry_loss_cost"]
    )

    print("Cost components and total cost: PASSED")

    # 7. Günlük stok işlemleri
    initial_inventory_df = pd.DataFrame({
        "sku_id": [sku_id],
        "lot_id": ["INITIAL_LOT"],
        "quantity": [10],
        "arrival_date": [
            pd.Timestamp("2025-01-01")
        ],
        "expiry_date": [
            order["arrival_date"]
        ]
    })

    (
        remaining_inventory_df,
        remaining_pending_df,
        daily_record

    ) = process_daily_inventory(
        inventory_df=initial_inventory_df,
        pending_orders_df=pending_df,
        scenario_id=scenario_id,
        sku_id=sku_id,
        current_date=order["arrival_date"],
        daily_demand=12,
        context=context
    )

    assert daily_record["initial_inventory"] == 10
    assert daily_record["delivered_quantity"] == 20
    assert daily_record["fulfilled_demand"] == 12
    assert daily_record["unmet_demand"] == 0
    assert daily_record["expired_quantity"] == 0
    assert daily_record["remaining_inventory"] == 18

    assert remaining_pending_df.empty

    assert remaining_inventory_df[
        "quantity"
    ].sum() == 18

    print("Daily inventory balance: PASSED")

    # 8. Günlük sipariş ve maliyet işlemleri
    updated_pending_df, updated_record = (
        process_daily_order_and_cost(
            pending_orders_df=remaining_pending_df,
            daily_record=daily_record,
            replication_id=replication_id,
            ordered_quantity=15,
            penalty_multiplier=penalty_multiplier,
            context=context
        )
    )

    assert updated_record["ordered_quantity"] == 15
    assert updated_record["pending_quantity"] == 15

    assert updated_pending_df["quantity"].sum() == 15

    assert np.isclose(
        updated_record["purchase_cost"],
        15 * params["unit_purchase_cost"]
    )

    assert initial_inventory_df["quantity"].sum() == 10

    print("Daily ordering and cost: PASSED")

    # 9. Sipariş verilmediğinde sabit maliyet oluşmaması
    no_order_cost = calculate_daily_inventory_cost(
        scenario_id,
        sku_id,
        0,
        18,
        0,
        0,
        penalty_multiplier,
        context
    )

    assert no_order_cost["purchase_cost"] == 0
    assert no_order_cost["fixed_order_cost"] == 0

    print("Zero-order cost: PASSED")

    print("\nALL INVENTORY TESTS PASSED.")


if __name__ == "__main__":
    main()