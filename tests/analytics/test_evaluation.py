import numpy as np
import pandas as pd

from src.analytics.evaluation import (
    COST_COMPONENTS,
    summarize_inventory_simulation,
    evaluate_inventory_simulation,
    compare_policy_results,
    calculate_reduction_pct
)


def main():

    # Kontrollü değerlendirme test verisi
    results_df = pd.DataFrame({

        "date": pd.date_range(
            "2025-01-04",
            periods=4
        ),

        "scenario_id": "S1",

        "sku_id": "SKU_01",

        "replication_id": 1,

        "model": "ARIMA",

        "policy": "Pilot",

        "penalty_multiplier": 10.0,

        "initial_inventory": [
            80, 70, 65, 30
        ],

        "daily_demand": [
            10, 5, 20, 40
        ],

        "fulfilled_demand": [
            10, 5, 20, 30
        ],

        "unmet_demand": [
            0, 0, 0, 10
        ],

        "expired_quantity": [
            0, 0, 15, 0
        ],

        "remaining_inventory": [
            70, 65, 30, 0
        ],

        "ordered_quantity": [
            0, 0, 0, 0
        ],

        "delivered_quantity": [
            0, 0, 0, 0
        ],

        "pending_quantity": [
            0, 0, 0, 0
        ],

        "purchase_cost": [
            0, 0, 0, 0
        ],

        "fixed_order_cost": [
            0, 0, 0, 0
        ],

        "holding_cost": [
            7.0, 6.5, 3.0, 0.0
        ],

        "stockout_cost": [
            0, 0, 0, 100
        ],

        "disposal_cost": [
            0, 0, 15, 0
        ],

        "min_stock_shortfall": [
            0, 0, 0, 5
        ],

        "min_stock_shortfall_cost": [
            0, 0, 0, 5
        ],

        "expiry_loss_cost": [
            0, 0, 165, 0
        ]
    })

    results_df["total_cost"] = (
        results_df[list(COST_COMPONENTS)]
        .sum(axis=1)
    )

    # 1. Talep göstergeleri
    summary = summarize_inventory_simulation(
        results_df
    )

    assert summary["total_demand"] == 75
    assert summary["fulfilled_demand"] == 65
    assert summary["unmet_demand"] == 10

    print("Demand metrics: PASSED")

    # 2. Servis seviyesi
    assert np.isclose(
        summary["service_level"],
        65 / 75
    )

    print("Service level: PASSED")

    # 3. Miat kaybı
    assert summary["expired_quantity"] == 15
    assert summary["expiry_loss_cost"] == 165

    print("Expiry metrics: PASSED")

    # 4. Toplam maliyet
    assert np.isclose(
        summary["total_cost"],
        136.5
    )

    assert np.isclose(
        summary["total_cost"],
        sum(
            summary[column]
            for column in COST_COMPONENTS
        )
    )

    print("Total cost and double counting: PASSED")

    # 5. Operasyonel göstergeler
    evaluation = evaluate_inventory_simulation(
        results_df
    )

    assert evaluation["simulation_days"] == 4
    assert evaluation["stockout_days"] == 1
    assert evaluation["order_days"] == 0
    assert evaluation["final_inventory"] == 0
    assert evaluation["final_pending_quantity"] == 0

    assert np.isclose(
        evaluation["service_level_pct"],
        86.6666666667
    )

    print("Operational metrics: PASSED")

    # 6. Politika karşılaştırması
    simple_df = results_df.copy()
    mip_df = results_df.copy()

    simple_df["policy"] = "Simple Reorder"
    mip_df["policy"] = "Final Weekly MIP"

    comparison_df = compare_policy_results(
        simple_df,
        mip_df
    )

    assert len(comparison_df) == 2

    assert comparison_df[
        "total_demand"
    ].eq(75).all()

    print("Policy comparison: PASSED")

    # 7. Yüzdesel azalma
    assert np.isclose(
        calculate_reduction_pct(100, 80),
        20.0
    )

    assert np.isclose(
        calculate_reduction_pct(100, 120),
        -20.0
    )

    assert np.isnan(
        calculate_reduction_pct(0, 0)
    )

    print("Percentage reduction: PASSED")

    # 8. Sıfır talep sınır durumu
    zero_demand_df = results_df.copy()

    zero_demand_df["daily_demand"] = 0
    zero_demand_df["fulfilled_demand"] = 0
    zero_demand_df["unmet_demand"] = 0

    zero_summary = summarize_inventory_simulation(
        zero_demand_df
    )

    assert np.isnan(
        zero_summary["service_level"]
    )

    print("Zero-demand boundary: PASSED")

    print("\nEVALUATION SUMMARY")

    print(
        pd.DataFrame([evaluation])
        .T.to_string(header=False)
    )

    print("\nALL EVALUATION TESTS PASSED.")


if __name__ == "__main__":
    main()
    