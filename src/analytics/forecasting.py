import warnings
from time import perf_counter

import numpy as np
import pandas as pd

from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tools.sm_exceptions import ConvergenceWarning

from .config import (
    ARIMA_ORDER,
    FORECAST_HORIZON,
    LIVE_FORECAST_MODEL,
    SCENARIO_IDS,
    TEST_START,
    TEST_END
)


# Senaryonun kullanacağı tahmin kaynağını belirler.
def get_forecast_source(scenario_id):

    if scenario_id not in SCENARIO_IDS:
        raise ValueError("Unknown scenario.")

    return "S2" if scenario_id == "S2" else "S1"


# Yalnızca tahmin başlangıcına kadar bilinen
# günlük talep değerlerini hazırlar.
def prepare_demand_history(
    demand_df,
    sku_id,
    origin_date
):

    origin_date = pd.Timestamp(origin_date)

    history_df = demand_df.loc[
        demand_df["sku_id"] == sku_id,
        ["date", "daily_demand"]
    ].copy()

    history_df["date"] = pd.to_datetime(
        history_df["date"]
    )

    history_df = history_df.loc[
        history_df["date"] <= origin_date
    ].sort_values("date")

    if history_df.empty:
        raise ValueError("Demand history is empty.")

    if history_df["date"].duplicated().any():
        raise ValueError("Duplicate demand dates.")

    history = (
        history_df
        .set_index("date")["daily_demand"]
        .asfreq("D")
        .astype(float)
    )

    if history.index.max() != origin_date:
        raise ValueError("History end date mismatch.")

    if history.isna().any():
        raise ValueError("Missing demand observations.")

    if not np.isfinite(history.to_numpy()).all():
        raise ValueError("Non-finite demand values.")

    if (history < 0).any():
        raise ValueError("Negative demand values.")

    return history


# Mevcut ARIMA tahmin algoritması.
def arima_forecast(
    train_series,
    order=ARIMA_ORDER,
    horizon=FORECAST_HORIZON
):

    if horizon <= 0:
        raise ValueError("Horizon must be positive.")

    if train_series.isna().any():
        raise ValueError(
            "Training series contains missing values."
        )

    start_time = perf_counter()

    with warnings.catch_warnings(record=True) as caught:

        warnings.simplefilter("always")

        model = ARIMA(
            train_series.astype(float),
            order=order
        )

        fitted_model = model.fit()

        raw_predictions = np.asarray(
            fitted_model.forecast(steps=horizon),
            dtype=float
        )

    elapsed_time = perf_counter() - start_time

    converged = bool(
        fitted_model.mle_retvals.get(
            "converged",
            False
        )
    )

    warning_messages = [
        str(w.message)
        for w in caught
    ]

    convergence_warning = any(
        issubclass(w.category, ConvergenceWarning)
        for w in caught
    )

    if not np.isfinite(raw_predictions).all():
        raise ValueError(
            "Non-finite ARIMA predictions."
        )

    negative_count = int(
        (raw_predictions < 0).sum()
    )

    predictions = np.maximum(
        raw_predictions,
        0.0
    )

    diagnostics = {
        "converged": converged,
        "convergence_warning": convergence_warning,
        "warning_count": len(warning_messages),
        "warning_messages": warning_messages,
        "negative_forecast_count": negative_count,
        "fit_time_seconds": elapsed_time
    }

    return predictions, diagnostics


# Haftalık rolling-origin tahmin takvimini oluşturur.
def generate_forecast_schedule(
    start_date=TEST_START,
    end_date=TEST_END
):

    start_date = pd.Timestamp(start_date)
    end_date = pd.Timestamp(end_date)

    if start_date > end_date:
        raise ValueError("Invalid date range.")

    records = []

    forecast_start = start_date
    fold_id = 1

    while forecast_start <= end_date:

        origin_date = (
            forecast_start
            - pd.Timedelta(days=1)
        )

        forecast_end = (
            forecast_start
            + pd.Timedelta(
                days=FORECAST_HORIZON - 1
            )
        )

        records.append({
            "fold_id": fold_id,
            "origin_date": origin_date,
            "forecast_start": forecast_start,
            "forecast_end": forecast_end,
            "forecast_days": FORECAST_HORIZON,
            "full_test_window": (
                forecast_end <= end_date
            )
        })

        forecast_start += pd.Timedelta(days=7)
        fold_id += 1

    return pd.DataFrame(records)


# Bir ürün için canlı talep tahmini gerçekleştirir.
def generate_sku_forecast(
    demand_df,
    sku_id,
    origin_date
):

    origin_date = pd.Timestamp(origin_date)

    history = prepare_demand_history(
        demand_df,
        sku_id,
        origin_date
    )

    predictions, diagnostics = arima_forecast(
        train_series=history
    )

    forecast_dates = pd.date_range(
        start=origin_date + pd.Timedelta(days=1),
        periods=FORECAST_HORIZON,
        freq="D"
    )

    forecast_df = pd.DataFrame({
        "model": LIVE_FORECAST_MODEL,
        "sku_id": sku_id,
        "origin_date": origin_date,
        "date": forecast_dates,
        "horizon_day": np.arange(
            1,
            FORECAST_HORIZON + 1
        ),
        "predicted_demand": predictions
    })

    diagnostics["sku_id"] = sku_id
    diagnostics["history_days"] = len(history)

    return forecast_df, diagnostics