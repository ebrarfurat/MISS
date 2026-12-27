import numpy as np
import pandas as pd

from src.analytics.config import (
    RESULTS_DIR,
    FORECAST_HORIZON
)

from src.analytics.data_generation import (
    load_sku_parameters,
    generate_historical_demand,
    generate_scenario_demand
)

from src.analytics.forecasting import (
    generate_sku_forecast,
    generate_forecast_schedule,
    get_forecast_source
)


# Mevcut ARIMA tahminlerini parçalı olarak okur.
def load_reference_forecasts():

    file_path = (
        RESULTS_DIR
        / "demand_forecasting"
        / "final_results"
        / "optimization_forecasts.csv"
    )

    records = []

    for chunk in pd.read_csv(
        file_path,
        parse_dates=["date", "origin_date"],
        chunksize=50000
    ):

        mask = (
            (chunk["model"] == "ARIMA")
            & (chunk["sku_id"] == "SKU_01")
            & (chunk["replication_id"] == 1)
            & (
                chunk["origin_date"].isin(
                    pd.to_datetime([
                        "2024-12-31",
                        "2025-03-04"
                    ])
                )
            )
        )

        selected = chunk.loc[mask]

        if not selected.empty:
            records.append(selected.copy())

    if not records:
        raise ValueError("Reference forecasts not found.")

    return pd.concat(
        records,
        ignore_index=True
    )


# Yeni tahminleri kayıtlı tahminlerle karşılaştırır.
def compare_forecasts(actual, expected):

    actual = actual.sort_values("date")
    expected = expected.sort_values("date")

    assert len(actual) == FORECAST_HORIZON
    assert len(expected) == FORECAST_HORIZON

    np.testing.assert_array_equal(
        actual["date"].to_numpy(),
        expected["date"].to_numpy()
    )

    np.testing.assert_allclose(
        actual["predicted_demand"].to_numpy(),
        expected["predicted_demand"].to_numpy(),
        rtol=1e-6,
        atol=1e-6
    )

    return float(
        np.max(
            np.abs(
                actual["predicted_demand"].to_numpy()
                - expected["predicted_demand"].to_numpy()
            )
        )
    )


def main():

    sku_df = load_sku_parameters()

    historical_df = generate_historical_demand(
        sku_df
    )

    reference_df = load_reference_forecasts()

    sku_id = "SKU_01"

    # 1. S1 ve S2 tahminlerinin doğrulanması
    for scenario_id in ["S1", "S2"]:

        scenario_df = generate_scenario_demand(
            sku_df,
            scenario_id,
            replication_id=1
        )

        demand_df = pd.concat(
            [
                historical_df[
                    ["sku_id", "date", "daily_demand"]
                ],
                scenario_df[
                    ["sku_id", "date", "daily_demand"]
                ]
            ],
            ignore_index=True
        )

        for origin_date in [
            "2024-12-31",
            "2025-03-04"
        ]:

            actual, diagnostics = generate_sku_forecast(
                demand_df,
                sku_id,
                origin_date
            )

            expected = reference_df.loc[
                (
                    reference_df["scenario_id"]
                    == scenario_id
                )
                & (
                    reference_df["origin_date"]
                    == pd.Timestamp(origin_date)
                )
            ]

            max_difference = compare_forecasts(
                actual,
                expected
            )

            print(
                f"{scenario_id} | {origin_date}: PASSED"
            )

            print(
                f"Maximum difference: {max_difference:.10f}"
            )

    # 2. Gelecekteki verilerden kaynaklanan
    # veri sızıntısının kontrolü
    origin_date = pd.Timestamp("2024-12-31")

    original_forecast, _ = generate_sku_forecast(
        demand_df,
        sku_id,
        origin_date
    )

    modified_df = demand_df.copy()

    modified_df.loc[
        modified_df["date"] > origin_date,
        "daily_demand"
    ] += 100000

    modified_forecast, _ = generate_sku_forecast(
        modified_df,
        sku_id,
        origin_date
    )

    np.testing.assert_allclose(
        original_forecast["predicted_demand"],
        modified_forecast["predicted_demand"],
        rtol=1e-10,
        atol=1e-10
    )

    print("Future data leakage check: PASSED")

    # 3. Senaryo ve tahmin kaynağı eşleştirmesi
    assert get_forecast_source("S1") == "S1"
    assert get_forecast_source("S2") == "S2"
    assert get_forecast_source("S3") == "S1"
    assert get_forecast_source("S4") == "S1"

    print("Scenario forecast mapping: PASSED")

    # 4. Haftalık tahmin takvimi
    schedule_df = generate_forecast_schedule()

    assert len(schedule_df) == 53

    assert (
        schedule_df["forecast_days"]
        == FORECAST_HORIZON
    ).all()

    print("Rolling-origin schedule: PASSED")

    print(
        "\nALL FORECASTING REGRESSION TESTS PASSED."
    )


if __name__ == "__main__":
    main()