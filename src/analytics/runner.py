import argparse
import json
import sys

import numpy as np
import pandas as pd

from .config import (
    RESULTS_DIR,
    SCENARIO_IDS,
    REPLICATION_COUNT,
    LIVE_FORECAST_MODEL,
    TEST_START,
    TEST_END
)

from .data_generation import (
    load_sku_parameters,
    generate_historical_demand,
    generate_scenario_parameters,
    generate_scenario_demand,
    generate_scenario_lead_times
)

from .forecasting import (
    generate_sku_forecast,
    get_forecast_source
)

from .inventory import InventoryContext

from .optimization import (
    create_live_forecast_provider,
    DEFAULT_PENALTY_MULTIPLIER
)

from .policies import (
    load_final_policy_parameters,
    create_simple_reorder_policy,
    create_mip_policy
)

from .simulation import (
    run_inventory_simulation
)

from .evaluation import (
    evaluate_inventory_simulation,
    compare_policy_results,
    calculate_reduction_pct
)


# Mevcut deneyin başlangıç stoklarını okur.
def load_initial_inventory(
    scenario_id,
    sku_id
):

    file_path = (
        RESULTS_DIR
        / "inventory_simulation"
        / "initial_inventory.csv"
    )

    inventory_df = pd.read_csv(
        file_path,
        parse_dates=[
            "arrival_date",
            "expiry_date"
        ]
    )

    selected_df = inventory_df.loc[
        (inventory_df["scenario_id"] == scenario_id)
        & (inventory_df["sku_id"] == sku_id)
    ].copy()

    if selected_df.empty:
        raise ValueError(
            "Initial inventory not found."
        )

    return selected_df[
        [
            "sku_id",
            "lot_id",
            "quantity",
            "arrival_date",
            "expiry_date"
        ]
    ].reset_index(drop=True)


# Analiz parametrelerini doğrular.
def validate_request(
    scenario_id,
    sku_id,
    replication_id,
    simulation_days,
    sku_df
):

    if scenario_id not in SCENARIO_IDS:
        raise ValueError("Unknown scenario.")

    if sku_id not in sku_df["sku_id"].values:
        raise ValueError("Unknown SKU.")

    if not 1 <= replication_id <= REPLICATION_COUNT:
        raise ValueError("Invalid replication ID.")

    maximum_days = (
        pd.Timestamp(TEST_END)
        - pd.Timestamp(TEST_START)
    ).days + 1

    if not 1 <= simulation_days <= maximum_days:
        raise ValueError("Invalid simulation duration.")


# Bir ürün için gerekli deney verilerini hazırlar.
def prepare_analysis(
    scenario_id,
    sku_id,
    replication_id,
    simulation_days
):

    sku_df = load_sku_parameters()

    validate_request(
        scenario_id,
        sku_id,
        replication_id,
        simulation_days,
        sku_df
    )

    historical_df = generate_historical_demand(
        sku_df
    )

    scenario_parameters_df = (
        generate_scenario_parameters(
            sku_df,
            scenario_id
        )
    )

    scenario_demand_df = generate_scenario_demand(
        sku_df,
        scenario_id,
        replication_id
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

    initial_lots_df = load_initial_inventory(
        scenario_id,
        sku_id
    )

    simulation_end = (
        pd.Timestamp(TEST_START)
        + pd.Timedelta(days=simulation_days - 1)
    )

    demand_df = scenario_demand_df.loc[
        (scenario_demand_df["sku_id"] == sku_id)
        & (
            scenario_demand_df["date"]
            <= simulation_end
        )
    ].copy()

    if len(demand_df) != simulation_days:
        raise ValueError(
            "Simulation demand length mismatch."
        )

    forecast_source = get_forecast_source(
        scenario_id
    )

    if forecast_source == scenario_id:

        forecast_demand_df = scenario_demand_df

    else:

        forecast_demand_df = generate_scenario_demand(
            sku_df,
            forecast_source,
            replication_id
        )

    return {
        "historical_df": historical_df,
        "scenario_demand_df": scenario_demand_df,
        "forecast_demand_df": forecast_demand_df,
        "forecast_source": forecast_source,
        "demand_df": demand_df,
        "initial_lots_df": initial_lots_df,
        "context": context
    }


# İki stok politikasını ortak koşullarda çalıştırır.
def run_analysis(
    scenario_id,
    sku_id,
    replication_id,
    simulation_days,
    custom_payload=None
):

    # Referans analiz akışını korur.
    if custom_payload is None:

        prepared = prepare_analysis(
            scenario_id,
            sku_id,
            replication_id,
            simulation_days
        )

    else:

        # Döngüsel import oluşmasını önlemek için burada yüklenir.
        from .custom_analysis import prepare_custom_analysis

        prepared = prepare_custom_analysis(
            custom_payload,
            scenario_id,
            replication_id,
            simulation_days
        )

        if prepared["sku_id"] != sku_id:
            raise ValueError("Custom SKU identifier mismatch.")

    context = prepared["context"]

    penalty_multiplier = (
        DEFAULT_PENALTY_MULTIPLIER
    )

    # İlk 14 günlük ARIMA tahmini
    first_origin = (
        pd.Timestamp(TEST_START)
        - pd.Timedelta(days=1)
    )

    first_forecast_df, diagnostics = (
        generate_sku_forecast(
            prepared["historical_df"],
            sku_id,
            first_origin
        )
    )

    # Simple Reorder politikası
    selected_parameters = None

    if custom_payload is None:

        # Referans ürünler için mevcut politika parametreleri
        policy_lookup = load_final_policy_parameters()

    else:

        # Kullanıcı ürünü için doğrulama dönemi kalibrasyonu
        from .custom_analysis import (
            calibrate_custom_simple_reorder
        )

        policy_lookup, selected_parameters = (
            calibrate_custom_simple_reorder(
                prepared,
                scenario_id
            )
        )

    simple_policy = create_simple_reorder_policy(
        scenario_id,
        sku_id,
        policy_lookup
    )

    # Weekly MIP politikası
    forecast_provider = (
        create_live_forecast_provider(
            prepared["historical_df"],
            prepared["forecast_demand_df"],
            prepared["forecast_source"],
            replication_id
        )
    )

    mip_policy, planning_records = create_mip_policy(
        forecast_provider=forecast_provider,
        parameter_lookup=context.cost_lookup,
        penalty_multiplier=penalty_multiplier
    )

    # İki politika için ortak simülasyon parametreleri
    common_parameters = {
        "scenario_id": scenario_id,
        "replication_id": replication_id,
        "sku_id": sku_id,
        "demand_df": prepared["demand_df"],
        "initial_lots_df": prepared["initial_lots_df"],
        "model_name": LIVE_FORECAST_MODEL,
        "penalty_multiplier": penalty_multiplier,
        "context": context
    }

    simple_results_df, _, _ = (
        run_inventory_simulation(
            **common_parameters,
            order_policy=simple_policy,
            policy_name="Simple Reorder"
        )
    )

    mip_results_df, _, _ = (
        run_inventory_simulation(
            **common_parameters,
            order_policy=mip_policy,
            policy_name="Final Weekly MIP"
        )
    )

    # Performans değerlendirmesi
    simple_summary = evaluate_inventory_simulation(
        simple_results_df
    )

    mip_summary = evaluate_inventory_simulation(
        mip_results_df
    )

    comparison_df = compare_policy_results(
        simple_results_df,
        mip_results_df
    )

    cost_reduction_pct = calculate_reduction_pct(
        simple_summary["total_cost"],
        mip_summary["total_cost"]
    )

    expiry_reduction_pct = calculate_reduction_pct(
        simple_summary["expired_quantity"],
        mip_summary["expired_quantity"]
    )

    return {
        "success": True,

        "analysis_mode": (
            "reference"
            if custom_payload is None
            else "custom"
        ),

        "simple_reorder_calibration": selected_parameters,

        "request": {
            "scenario_id": scenario_id,
            "sku_id": sku_id,
            "replication_id": replication_id,
            "simulation_days": simulation_days
        },

        "configuration": {
            "forecast_model": LIVE_FORECAST_MODEL,
            "forecast_source": prepared["forecast_source"],
            "forecast_horizon": len(first_forecast_df),
            "penalty_multiplier": penalty_multiplier
        },

        "forecast": first_forecast_df.to_dict(
            orient="records"
        ),

        "forecast_diagnostics": diagnostics,

        "simple_reorder": {
            "summary": simple_summary,
            "daily_results": simple_results_df.to_dict(
                orient="records"
            )
        },

        "weekly_mip": {
            "summary": mip_summary,
            "daily_results": mip_results_df.to_dict(
                orient="records"
            ),
            "planning_records": planning_records
        },

        "comparison": {
            "cost_reduction_pct": cost_reduction_pct,
            "expiry_reduction_pct": expiry_reduction_pct,
            "results": comparison_df.to_dict(
                orient="records"
            )
        }
    }


# Python ve pandas değerlerini geçerli JSON tiplerine dönüştürür.
def make_json_safe(value):

    if isinstance(value, dict):

        return {
            key: make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):

        return [
            make_json_safe(item)
            for item in value
        ]

    if isinstance(value, pd.DataFrame):

        return make_json_safe(
            value.to_dict(orient="records")
        )

    if isinstance(value, np.ndarray):

        return make_json_safe(value.tolist())

    if value is pd.NaT or value is pd.NA:

        return None

    if isinstance(value, pd.Timestamp):

        return value.isoformat()

    if isinstance(value, np.generic):

        return make_json_safe(value.item())

    if isinstance(value, float):

        if not np.isfinite(value):

            return None

    return value


# Komut satırı üzerinden analiz parametrelerini alır.
def main():

    parser = argparse.ArgumentParser(
        description="Medicine Inventory Analytics"
    )

    parser.add_argument(
        "--scenario",
        required=True,
        choices=SCENARIO_IDS
    )

    parser.add_argument(
        "--sku",
        required=True
    )

    parser.add_argument(
        "--replication",
        type=int,
        default=1
    )

    parser.add_argument(
        "--days",
        type=int,
        default=14
    )

    # Kullanıcı ürününün JSON girdisini standart girişten alır.
    parser.add_argument(
        "--custom-input",
        action="store_true"
    )

    args = parser.parse_args()

    try:

        custom_payload = None

        if args.custom_input:

            custom_payload = json.load(sys.stdin)

            if not isinstance(custom_payload, dict):
                raise ValueError(
                    "Invalid custom input payload."
                )

        result = run_analysis(
            scenario_id=args.scenario,
            sku_id=args.sku,
            replication_id=args.replication,
            simulation_days=args.days,
            custom_payload=custom_payload
        )

        safe_result = make_json_safe(result)

        print(
            json.dumps(
                safe_result,
                ensure_ascii=True,
                allow_nan=False
            )
        )

        return 0

    except Exception as error:

        import traceback
        traceback.print_exc()

        print(
            json.dumps({
                "success": False,
                "error": str(error),
                "error_type": type(error).__name__
            })
        )

        return 1


if __name__ == "__main__":

    sys.exit(main())