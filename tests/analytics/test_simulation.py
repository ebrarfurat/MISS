import numpy as np
import pandas as pd

from src.analytics.data_generation import (
    load_sku_parameters,
    generate_historical_demand,
    generate_scenario_parameters,
    generate_scenario_demand,
    generate_scenario_lead_times
)

from src.analytics.inventory import (
    InventoryContext
)

from src.analytics.optimization import (
    create_live_forecast_provider
)

from src.analytics.policies import (
    load_final_policy_parameters,
    create_simple_reorder_policy,
    create_mip_policy
)

from src.analytics.simulation import (
    run_inventory_simulation
)


# Günlük simülasyon sonuçlarını doğrular.
def validate_daily_results(results_df):

    assert (
        results_df["initial_inventory"]
        + results_df["delivered_quantity"]
        ==
        results_df["fulfilled_demand"]
        + results_df["expired_quantity"]
        + results_df["remaining_inventory"]
    ).all()

    assert (
        results_df["daily_demand"]
        ==
        results_df["fulfilled_demand"]
        + results_df["unmet_demand"]
    ).all()

    cost_columns = [
        "purchase_cost",
        "fixed_order_cost",
        "holding_cost",
        "stockout_cost",
        "disposal_cost",
        "min_stock_shortfall_cost"
    ]

    np.testing.assert_allclose(
        results_df["total_cost"],
        results_df[cost_columns].sum(axis=1),
        rtol=1e-10,
        atol=1e-8
    )

    quantity_columns = [
        "initial_inventory",
        "delivered_quantity",
        "daily_demand",
        "fulfilled_demand",
        "unmet_demand",
        "expired_quantity",
        "remaining_inventory",
        "ordered_quantity",
        "pending_quantity"
    ]

    assert (
        results_df[quantity_columns] >= 0
    ).all().all()

    assert (
        results_df[cost_columns] >= 0
    ).all().all()

    assert np.array_equal(
        results_df["remaining_inventory"]
        .iloc[:-1].to_numpy(),

        results_df["initial_inventory"]
        .iloc[1:].to_numpy()
    )


def main():

    scenario_id = "S1"
    sku_id = "SKU_01"
    replication_id = 1
    penalty_multiplier = 10.0

    sku_df = load_sku_parameters()

    scenario_parameters_df = (
        generate_scenario_parameters(
            sku_df,
            scenario_id
        )
    )

    scenario_lead_times_df = (
        generate_scenario_lead_times(
            sku_df,
            scenario_id,
            replication_id
        )
    )

    context = InventoryContext(
        scenario_parameters_df,
        scenario_lead_times_df
    )

    # 1. Mevcut FEFO pilot deneyini doğrula.
    pilot_lots_df = pd.DataFrame({
        "sku_id": [sku_id, sku_id],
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

    pilot_demand_df = pd.DataFrame({
        "sku_id": sku_id,
        "date": pd.date_range(
            "2025-01-04",
            periods=4
        ),
        "daily_demand": [10, 5, 20, 40]
    })

    def no_order_policy(**kwargs):
        return 0

    pilot_results_df, _, _ = (
        run_inventory_simulation(
            scenario_id=scenario_id,
            replication_id=replication_id,
            sku_id=sku_id,
            demand_df=pilot_demand_df,
            initial_lots_df=pilot_lots_df,
            order_policy=no_order_policy,
            policy_name="Pilot",
            model_name="ARIMA",
            penalty_multiplier=penalty_multiplier,
            context=context
        )
    )

    assert pilot_results_df[
        "fulfilled_demand"
    ].tolist() == [10, 5, 20, 30]

    assert pilot_results_df[
        "unmet_demand"
    ].tolist() == [0, 0, 0, 10]

    assert pilot_results_df[
        "expired_quantity"
    ].tolist() == [0, 0, 15, 0]

    assert pilot_results_df[
        "remaining_inventory"
    ].tolist() == [70, 65, 30, 0]

    validate_daily_results(
        pilot_results_df
    )

    print("Integrated FEFO pilot: PASSED")

    # 2. Ortak deney koşullarını hazırla.
    historical_df = generate_historical_demand(
        sku_df
    )

    scenario_demand_df = generate_scenario_demand(
        sku_df,
        scenario_id,
        replication_id
    )

    demand_df = scenario_demand_df.loc[
        (scenario_demand_df["sku_id"] == sku_id)
        & (
            scenario_demand_df["date"].between(
                "2025-01-01",
                "2025-01-14"
            )
        )
    ].copy()

    initial_lots_df = pd.DataFrame({
        "sku_id": [sku_id, sku_id],
        "lot_id": ["INITIAL_01", "INITIAL_02"],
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

    original_lots_df = initial_lots_df.copy(
        deep=True
    )

    # 3. Simple Reorder simülasyonu
    policy_lookup = load_final_policy_parameters()

    simple_policy = create_simple_reorder_policy(
        scenario_id,
        sku_id,
        policy_lookup
    )

    simple_results_df, _, _ = (
        run_inventory_simulation(
            scenario_id=scenario_id,
            replication_id=replication_id,
            sku_id=sku_id,
            demand_df=demand_df,
            initial_lots_df=initial_lots_df,
            order_policy=simple_policy,
            policy_name="Simple Reorder",
            model_name="ARIMA",
            penalty_multiplier=penalty_multiplier,
            context=context
        )
    )

    assert len(simple_results_df) == 14

    validate_daily_results(simple_results_df)

    print("Simple Reorder simulation: PASSED")

    # 4. Weekly MIP simülasyonu
    forecast_provider = (
        create_live_forecast_provider(
            historical_df,
            scenario_demand_df,
            scenario_id,
            replication_id
        )
    )

    mip_policy, planning_records = create_mip_policy(
        forecast_provider=forecast_provider,
        parameter_lookup=context.cost_lookup,
        penalty_multiplier=penalty_multiplier
    )

    mip_results_df, _, _ = (
        run_inventory_simulation(
            scenario_id=scenario_id,
            replication_id=replication_id,
            sku_id=sku_id,
            demand_df=demand_df,
            initial_lots_df=initial_lots_df,
            order_policy=mip_policy,
            policy_name="Final Weekly MIP",
            model_name="ARIMA",
            penalty_multiplier=penalty_multiplier,
            context=context
        )
    )

    assert len(mip_results_df) == 14

    validate_daily_results(mip_results_df)

    print("Weekly MIP simulation: PASSED")

    # 5. Haftalık yeniden planlama
    planning_df = pd.DataFrame(
        planning_records
    )

    assert len(planning_df) == 2

    assert planning_df["status"].isin([
        "OPTIMAL",
        "FEASIBLE"
    ]).all()

    print("Weekly replanning: PASSED")

    # 6. Ortak deney koşulları
    np.testing.assert_array_equal(
        simple_results_df["daily_demand"],
        mip_results_df["daily_demand"]
    )

    assert simple_results_df.iloc[0][
        "initial_inventory"
    ] == mip_results_df.iloc[0][
        "initial_inventory"
    ] == 80

    pd.testing.assert_frame_equal(
        initial_lots_df,
        original_lots_df
    )

    print("Shared simulation conditions: PASSED")

    # 7. Karşılaştırmalı test sonuçları
    comparison_df = pd.DataFrame([
        {
            "policy": results["policy"].iloc[0],
            "total_demand":
                results["daily_demand"].sum(),
            "fulfilled_demand":
                results["fulfilled_demand"].sum(),
            "unmet_demand":
                results["unmet_demand"].sum(),
            "expired_quantity":
                results["expired_quantity"].sum(),
            "total_cost":
                results["total_cost"].sum()
        }

        for results in [
            simple_results_df,
            mip_results_df
        ]
    ])

    print("\nSIMULATION COMPARISON")

    print(
        comparison_df.round(4)
        .to_string(index=False)
    )

    print("\nALL SIMULATION TESTS PASSED.")


if __name__ == "__main__":
    main()