import numpy as np
import pandas as pd


# Toplam maliyeti oluşturan altı bileşen
COST_COMPONENTS = (
    "purchase_cost",
    "fixed_order_cost",
    "holding_cost",
    "stockout_cost",
    "disposal_cost",
    "min_stock_shortfall_cost"
)


# Stok simülasyonunun performansını özetler.
def summarize_inventory_simulation(results_df):

    if results_df.empty:
        raise ValueError("Simulation results are empty.")

    total_demand = int(
        results_df["daily_demand"].sum()
    )

    fulfilled_demand = int(
        results_df["fulfilled_demand"].sum()
    )

    unmet_demand = int(
        results_df["unmet_demand"].sum()
    )

    service_level = (
        fulfilled_demand / total_demand
        if total_demand > 0 else np.nan
    )

    summary = {
        "total_demand": total_demand,

        "fulfilled_demand": fulfilled_demand,

        "unmet_demand": unmet_demand,

        "service_level": service_level,

        "expired_quantity": int(
            results_df["expired_quantity"].sum()
        ),

        "total_ordered_quantity": int(
            results_df["ordered_quantity"].sum()
        ),

        "total_delivered_quantity": int(
            results_df["delivered_quantity"].sum()
        ),

        "purchase_cost": float(
            results_df["purchase_cost"].sum()
        ),

        "fixed_order_cost": float(
            results_df["fixed_order_cost"].sum()
        ),

        "holding_cost": float(
            results_df["holding_cost"].sum()
        ),

        "stockout_cost": float(
            results_df["stockout_cost"].sum()
        ),

        "disposal_cost": float(
            results_df["disposal_cost"].sum()
        ),

        "min_stock_shortfall": int(
            results_df["min_stock_shortfall"].sum()
        ),

        "min_stock_shortfall_cost": float(
            results_df["min_stock_shortfall_cost"].sum()
        ),

        "expiry_loss_cost": float(
            results_df["expiry_loss_cost"].sum()
        ),

        "total_cost": float(
            results_df["total_cost"].sum()
        )
    }

    return summary


# API için ek operasyonel göstergeleri hesaplar.
def evaluate_inventory_simulation(results_df):

    summary = summarize_inventory_simulation(
        results_df
    )

    results_df = results_df.sort_values("date")

    summary.update({
        "simulation_days": int(
            results_df["date"].nunique()
        ),

        "service_level_pct": (
            summary["service_level"] * 100
        ),

        "stockout_days": int(
            (results_df["unmet_demand"] > 0).sum()
        ),

        "order_days": int(
            (results_df["ordered_quantity"] > 0).sum()
        ),

        "final_inventory": int(
            results_df["remaining_inventory"].iloc[-1]
        ),

        "final_pending_quantity": int(
            results_df["pending_quantity"].iloc[-1]
        )
    })

    for column in [
        "scenario_id",
        "replication_id",
        "sku_id",
        "model",
        "policy",
        "penalty_multiplier"
    ]:

        if column in results_df.columns:

            if results_df[column].nunique(
                dropna=False
            ) != 1:

                raise ValueError(
                    f"Multiple values found: {column}"
                )

            value = results_df[column].iloc[0]

            if isinstance(value, np.generic):
                value = value.item()

            summary[column] = value

    return summary


# İki sipariş politikasının sonuçlarını karşılaştırır.
def compare_policy_results(
    simple_results_df,
    mip_results_df
):

    simple = evaluate_inventory_simulation(
        simple_results_df
    )

    mip = evaluate_inventory_simulation(
        mip_results_df
    )

    # Karşılaştırılan deney koşullarının kontrolü
    for key in [
        "scenario_id",
        "replication_id",
        "sku_id",
        "model",
        "penalty_multiplier",
        "simulation_days",
        "total_demand"
    ]:

        if key in simple and key in mip:

            if simple[key] != mip[key]:

                raise ValueError(
                    f"Comparison condition mismatch: {key}"
                )

    condition_columns = [
        "date",
        "daily_demand"
    ]

    pd.testing.assert_frame_equal(
        simple_results_df[condition_columns]
        .sort_values("date")
        .reset_index(drop=True),

        mip_results_df[condition_columns]
        .sort_values("date")
        .reset_index(drop=True)
    )

    simple_initial = (
        simple_results_df.sort_values("date")
        ["initial_inventory"].iloc[0]
    )

    mip_initial = (
        mip_results_df.sort_values("date")
        ["initial_inventory"].iloc[0]
    )

    if simple_initial != mip_initial:
        raise ValueError("Initial inventory mismatch.")

    comparison_df = pd.DataFrame([
        simple,
        mip
    ])

    return comparison_df


# Referans politikaya göre yüzdesel azalmayı hesaplar.
def calculate_reduction_pct(
    reference_value,
    comparison_value
):

    if reference_value == 0:
        return np.nan

    return (
        (reference_value - comparison_value)
        / reference_value
        * 100
    )
