import numpy as np
import pandas as pd

from src.analytics.config import RESULTS_DIR
from src.analytics.data_generation import (
    load_sku_parameters, generate_scenario_parameters,
    generate_scenario_lead_times, generate_historical_demand,
    generate_scenario_demand,
)
from src.analytics.inventory import (
    InventoryContext, create_empty_pending_orders,
    process_daily_inventory, get_pending_order_information,
)
from src.analytics.optimization import (
    extend_planning_forecast, get_weekly_mip_planning_days,
    prepare_mip_pending_orders, create_live_forecast_provider,
    create_weekly_mip_order_plan, create_weekly_mip_order_policy,
    extract_grouped_mip_daily_results, extract_grouped_mip_cost_results,
    DEFAULT_PENALTY_MULTIPLIER,
)


def main():
    scenario_id, replication_id, sku_id = "S1", 1, "SKU_01"
    current_date = pd.Timestamp("2025-01-01")
    sku_df = load_sku_parameters()
    # Tek ürün için plan kuruyoruz, fakat RNG sırasını korumak için
    # veri üretimini orijinal 20 ürün üzerinde gerçekleştiriyoruz.
    parameters = generate_scenario_parameters(sku_df, scenario_id)
    leads = generate_scenario_lead_times(sku_df, scenario_id, replication_id)
    context = InventoryContext(parameters, leads)
    lookup = context.cost_lookup
    history = generate_historical_demand(sku_df)
    demand = generate_scenario_demand(sku_df, scenario_id, replication_id)
    provider = create_live_forecast_provider(history, demand, scenario_id, replication_id)

    np.testing.assert_allclose(extend_planning_forecast([1, 2, 3], 5), [1, 2, 3, 2, 2])
    print("Forecast extension: PASSED")
    days = get_weekly_mip_planning_days(scenario_id, sku_id, lookup)
    nominal = int(lookup.loc[(scenario_id, sku_id), "nominal_lead_time"])
    assert days == max(14, nominal + 6)
    planning = provider(scenario_id, replication_id, "ARIMA", sku_id, current_date, days)
    assert len(planning) == days
    assert planning["date"].iloc[0] == current_date + pd.Timedelta(days=1)
    assert planning["origin_date"].eq(pd.Timestamp("2024-12-31")).all()
    print("Weekly horizon and forecast origin: PASSED")

    # Gerçek varış tarihi değişse bile MIP'in beklenen varışı değişmemeli.
    pending = pd.DataFrame({"sku_id": [sku_id], "order_id": ["TEST"],
                            "order_date": [current_date - pd.Timedelta(days=nominal)],
                            "arrival_date": [current_date + pd.Timedelta(days=2)],
                            "quantity": [10]})
    a = prepare_mip_pending_orders(pending, scenario_id, sku_id, current_date, lookup)
    pending["arrival_date"] += pd.Timedelta(days=3)
    b = prepare_mip_pending_orders(pending, scenario_id, sku_id, current_date, lookup)
    pd.testing.assert_frame_equal(a, b)
    assert a["expected_arrival_date"].iloc[0] == current_date + pd.Timedelta(days=1)
    print("Pending order information boundary: PASSED")

    # Nihai deneyin ilk günündeki gerçek stok ve talebi kullan.
    inventory_dir = RESULTS_DIR / "inventory_simulation"
    initial = pd.read_csv(inventory_dir / "initial_inventory.csv", parse_dates=["arrival_date", "expiry_date"])
    initial = initial.loc[(initial["scenario_id"] == scenario_id) & (initial["sku_id"] == sku_id)].drop(columns="scenario_id").copy()
    assert not initial.empty
    daily_demand = int(demand.loc[(demand["sku_id"] == sku_id) & (demand["date"] == current_date), "daily_demand"].iloc[0])
    lots, orders, _ = process_daily_inventory(initial, create_empty_pending_orders(), scenario_id, sku_id, current_date, daily_demand, context)
    visible_orders = get_pending_order_information(orders)
    plan, result = create_weekly_mip_order_plan(scenario_id, replication_id, sku_id, current_date, lots, visible_orders, "ARIMA", DEFAULT_PENALTY_MULTIPLIER, provider, lookup)
    assert result["has_solution"]
    assert result["solver"].VerifySolution(1e-4, True)
    assert len(plan) == 7
    assert (plan["ordered_quantity"] >= 0).all()
    assert pd.DatetimeIndex(plan["order_date"]).equals(pd.date_range(current_date, periods=7))
    daily = extract_grouped_mip_daily_results(result)
    np.testing.assert_allclose(daily["fulfilled_demand"] + daily["unmet_demand"], daily["predicted_demand"], atol=1e-4, rtol=0)
    costs = extract_grouped_mip_cost_results(result).set_index("cost_component")["cost"]
    np.testing.assert_allclose(costs["total_cost"], result["objective_value"], rtol=1e-8, atol=1e-3)
    print("MIP solution and cost balance: PASSED")

    # Orijinal planlama sonucunu parçalı okuyarak karşılaştır.
    path = inventory_dir / "final_results" / "final_planning_results.csv"
    matches = []
    for chunk in pd.read_csv(path, chunksize=50000, parse_dates=["planning_date"]):
        mask = (chunk["scenario_id"].eq(scenario_id) & chunk["replication_id"].eq(replication_id)
                & chunk["sku_id"].eq(sku_id) & chunk["model"].eq("ARIMA")
                & chunk["planning_date"].eq(current_date))
        if mask.any():
            matches.append(chunk.loc[mask])
    assert matches, "Saved planning record not found."
    reference = pd.concat(matches, ignore_index=True)
    assert len(reference) == 1
    ref = reference.iloc[0]
    assert int(ref["planning_days"]) == days
    assert float(ref["penalty_multiplier"]) == DEFAULT_PENALTY_MULTIPLIER
    print("Saved status:", ref["status"], "Live status:", result["status_name"])
    print("Saved objective:", ref["objective_value"], "Live objective:", result["objective_value"])
    print("Saved weekly orders:", ref["planned_order_quantity"], "Live weekly orders:", plan["ordered_quantity"].sum())
    if ref["status"] != "OPTIMAL" or result["status_name"] != "OPTIMAL":
        raise AssertionError("At least one solution is time-limited; inspect before claiming regression equivalence.")
    np.testing.assert_allclose(result["objective_value"], ref["objective_value"], rtol=1e-6, atol=1e-4)
    # Eşit amaç değeri farklı optimal sipariş planlarına izin verebilir.
    assert int(plan["ordered_quantity"].sum()) == int(ref["planned_order_quantity"]), "Inspect possible alternative optimal plan."
    print("Saved MIP planning regression: PASSED")
    print(plan.to_string(index=False))
    print("\nALL OPTIMIZATION TESTS PASSED.")


if __name__ == "__main__":
    main()
