import math

import pandas as pd
import numpy as np

from .config import (
    TRAIN_VALIDATION_SEED,
    VALIDATION_START,
    VALIDATION_END,
    TEST_START,
    FORECAST_HORIZON,
    LIVE_FORECAST_MODEL
)

from .custom_input import prepare_custom_input

from .data_generation import (
    generate_historical_demand,
    generate_scenario_parameters,
    generate_scenario_demand,
    generate_scenario_lead_times,
    generate_lead_time_offsets
)

from .forecasting import (
    generate_sku_forecast,
    get_forecast_source
)

from .inventory import InventoryContext

from .optimization import DEFAULT_PENALTY_MULTIPLIER

from .policies import create_simple_reorder_policy

from .simulation import run_inventory_simulation

from .runner import validate_request


# Kullanıcı ürünü için analiz verilerini hazırlar.
def prepare_custom_analysis(
    payload,
    scenario_id,
    replication_id,
    simulation_days
):

    sku_df, initial_lots_df = prepare_custom_input(
        payload,
        scenario_id
    )

    sku_id = sku_df.iloc[0]["sku_id"]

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

    simulation_end = (
        pd.Timestamp(TEST_START)
        + pd.Timedelta(days=simulation_days - 1)
    )

    demand_df = scenario_demand_df.loc[
        scenario_demand_df["date"] <= simulation_end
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
        "sku_id": sku_id,
        "sku_df": sku_df,
        "historical_df": historical_df,
        "scenario_parameters_df": scenario_parameters_df,
        "scenario_demand_df": scenario_demand_df,
        "forecast_demand_df": forecast_demand_df,
        "forecast_source": forecast_source,
        "demand_df": demand_df,
        "initial_lots_df": initial_lots_df,
        "context": context
    }


# Doğrulama dönemindeki haftalık ARIMA tahminlerini üretir.
def generate_validation_forecasts(
    historical_df,
    sku_id
):

    validation_start = pd.Timestamp(
        VALIDATION_START
    )

    validation_end = pd.Timestamp(
        VALIDATION_END
    )

    origins = pd.date_range(
        start=validation_start - pd.Timedelta(days=1),
        end=validation_end - pd.Timedelta(days=1),
        freq="7D"
    )

    forecast_records = []

    for origin in origins:

        forecast_df, _ = generate_sku_forecast(
            historical_df,
            sku_id,
            origin
        )

        forecast_records.append(forecast_df)

    forecasts = pd.concat(
        forecast_records,
        ignore_index=True
    )

    # Yalnızca doğrulama dönemindeki tahminleri kullanır.
    forecasts = forecasts.loc[
        forecasts["date"].between(
            validation_start,
            validation_end
        )
    ].copy()

    # Her gün için mevcut en güncel tahmini seçer.
    forecasts = (
        forecasts
        .sort_values(["date", "origin_date"])
        .drop_duplicates(
            subset=["date"],
            keep="last"
        )
        .reset_index(drop=True)
    )

    expected_dates = pd.date_range(
        validation_start,
        validation_end,
        freq="D"
    )

    if not pd.DatetimeIndex(
        forecasts["date"]
    ).equals(expected_dates):

        raise ValueError(
            "Validation forecast coverage mismatch."
        )

    return forecasts


# Doğrulama dönemi için ortak simülasyon koşullarını hazırlar.
def prepare_validation_context(
    prepared,
    scenario_id
):

    validation_start = pd.Timestamp(
        VALIDATION_START
    )

    validation_end = pd.Timestamp(
        VALIDATION_END
    )

    sku_id = prepared["sku_id"]

    sku_df = prepared["sku_df"]

    parameters_df = prepared[
        "scenario_parameters_df"
    ]

    dates = pd.date_range(
        validation_start,
        validation_end,
        freq="D"
    )

    demand_df = prepared["historical_df"].loc[
        prepared["historical_df"]["date"].between(
            validation_start,
            validation_end
        )
    ].copy()

    demand_df["scenario_id"] = scenario_id
    demand_df["replication_id"] = 1
    demand_df["seed"] = TRAIN_VALIDATION_SEED

    # Doğrulama dönemindeki tedarik sürelerini üretir.
    lead_times_df = generate_lead_time_offsets(
        sku_df,
        dates,
        TRAIN_VALIDATION_SEED
    )

    lead_times_df = lead_times_df.merge(
        parameters_df[
            ["sku_id", "nominal_lead_time"]
        ],
        on="sku_id",
        how="left",
        validate="many_to_one"
    )

    lead_times_df["scenario_id"] = scenario_id
    lead_times_df["replication_id"] = 1
    lead_times_df["seed"] = TRAIN_VALIDATION_SEED

    lead_times_df["actual_lead_time"] = (
        np.maximum(
            1,
            lead_times_df["nominal_lead_time"]
            + lead_times_df["lead_time_offset"]
        ).astype(int)
    )

    context = InventoryContext(
        parameters_df,
        lead_times_df
    )

    parameters = context.cost_lookup.loc[
        (scenario_id, sku_id)
    ]

    # Doğrulama başlangıç stoğunu oluşturur.
    initial_quantity = int(
        parameters["min_stock_level"]
    )

    shelf_life_days = int(
        parameters["shelf_life_days"]
    )

    initial_lots_df = pd.DataFrame([{
        "sku_id": sku_id,
        "lot_id": f"{sku_id}_VALIDATION_INIT",
        "quantity": initial_quantity,
        "arrival_date": validation_start,
        "expiry_date": (
            validation_start
            + pd.Timedelta(
                days=shelf_life_days - 1
            )
        )
    }])

    # Sıfır miktarlı başlangıç lotlarını çıkarır.
    initial_lots_df = initial_lots_df.loc[
        initial_lots_df["quantity"] > 0
    ].reset_index(drop=True)

    return context, demand_df, initial_lots_df


# Yeni ürün için Simple Reorder parametrelerini belirler.
def calibrate_custom_simple_reorder(
    prepared,
    scenario_id
):

    sku_id = prepared["sku_id"]

    forecasts = generate_validation_forecasts(
        prepared["historical_df"],
        sku_id
    )

    mean_forecast = float(
        forecasts["predicted_demand"].mean()
    )

    if not math.isfinite(mean_forecast):
        raise ValueError(
            "Invalid validation forecast."
        )

    context, demand_df, initial_lots_df = (
        prepare_validation_context(
            prepared,
            scenario_id
        )
    )

    parameters = context.cost_lookup.loc[
        (scenario_id, sku_id)
    ]

    nominal_lead_time = int(
        parameters["nominal_lead_time"]
    )

    min_stock_level = int(
        parameters["min_stock_level"]
    )

    reorder_point = (
        math.ceil(
            mean_forecast * nominal_lead_time
        )
        + min_stock_level
    )

    candidates = []

    # Önceki deneylerde kullanılan üç aday stok süresi
    for extra_stock_days in (3, 7, 14):

        target_stock_level = (
            reorder_point
            + math.ceil(
                mean_forecast * extra_stock_days
            )
        )

        candidate = {
            "scenario_id": scenario_id,
            "sku_id": sku_id,
            "forecast_model": LIVE_FORECAST_MODEL,
            "mean_arima_forecast": mean_forecast,
            "nominal_lead_time": nominal_lead_time,
            "min_stock_level": min_stock_level,
            "extra_stock_days": extra_stock_days,
            "reorder_point": reorder_point,
            "target_stock_level": target_stock_level,
            "penalty_multiplier": DEFAULT_PENALTY_MULTIPLIER
        }

        policy_lookup = pd.DataFrame(
            [candidate]
        ).set_index(
            ["scenario_id", "sku_id"]
        )

        policy = create_simple_reorder_policy(
            scenario_id,
            sku_id,
            policy_lookup
        )

        daily_results, _, _ = (
            run_inventory_simulation(
                scenario_id=scenario_id,
                replication_id=1,
                sku_id=sku_id,
                demand_df=demand_df,
                initial_lots_df=initial_lots_df.copy(),
                model_name=LIVE_FORECAST_MODEL,
                penalty_multiplier=DEFAULT_PENALTY_MULTIPLIER,
                context=context,
                order_policy=policy,
                policy_name="Simple Reorder"
            )
        )

        candidate["total_cost"] = float(
            daily_results["total_cost"].sum()
        )

        candidate["unmet_demand"] = int(
            daily_results["unmet_demand"].sum()
        )

        candidates.append(candidate)

    # Maliyet, karşılanamayan talep ve ek stok gününe göre seçer.
    candidates_df = (
        pd.DataFrame(candidates)
        .sort_values([
            "total_cost",
            "unmet_demand",
            "extra_stock_days"
        ])
        .reset_index(drop=True)
    )

    selected_parameters = candidates_df.iloc[0].to_dict()

    policy_lookup = pd.DataFrame(
        [selected_parameters]
    ).set_index(
        ["scenario_id", "sku_id"]
    )

    return policy_lookup, selected_parameters