import pandas as pd

from src.analytics.config import DATA_DIR, SCENARIO_IDS

from src.analytics.data_generation import (
    load_sku_parameters,
    generate_historical_demand,
    generate_scenario_demand,
    generate_scenario_parameters,
    generate_scenario_lead_times
)


def compare_dataframes(actual, expected, keys):

    expected = expected[actual.columns]

    actual = actual.sort_values(keys).reset_index(drop=True)
    expected = expected.sort_values(keys).reset_index(drop=True)

    pd.testing.assert_frame_equal(
        actual,
        expected,
        check_dtype=False,
        check_exact=False,
        rtol=1e-10,
        atol=1e-12
    )


def load_replication(file_path, date_column, replication_id):

    records = []

    for chunk in pd.read_csv(
        file_path,
        parse_dates=[date_column],
        chunksize=50000
    ):
        selected = chunk.loc[
            chunk["replication_id"] == replication_id
        ]

        if not selected.empty:
            records.append(selected.copy())

    return pd.concat(records, ignore_index=True)


def main():

    sku_df = load_sku_parameters()

    # 1. Geçmiş talep verisinin doğrulanması
    historical_reference = pd.read_csv(
        DATA_DIR / "raw" / "historical_demand.csv",
        parse_dates=["date"]
    )

    historical_actual = generate_historical_demand(sku_df)

    compare_dataframes(
        historical_actual,
        historical_reference,
        ["sku_id", "date"]
    )

    print("Historical demand: PASSED")

    # 2. Senaryo ürün parametrelerinin doğrulanması
    parameter_reference = pd.read_csv(
        DATA_DIR / "processed" / "scenario_sku_parameters.csv"
    )

    # 3. İlk bağımsız deney tekrarının okunması
    replication_id = 1

    demand_reference = load_replication(
        DATA_DIR / "processed" / "scenario_demand.csv",
        "date",
        replication_id
    )

    lead_time_reference = load_replication(
        DATA_DIR / "processed" / "scenario_lead_times.csv",
        "order_date",
        replication_id
    )

    # 4. Dört senaryonun ayrı ayrı doğrulanması
    for scenario_id in SCENARIO_IDS:

        actual_parameters = generate_scenario_parameters(
            sku_df,
            scenario_id
        )

        expected_parameters = parameter_reference.loc[
            parameter_reference["scenario_id"] == scenario_id
        ]

        compare_dataframes(
            actual_parameters,
            expected_parameters,
            ["sku_id"]
        )

        print(f"{scenario_id} parameters: PASSED")

        actual_demand = generate_scenario_demand(
            sku_df,
            scenario_id,
            replication_id
        )

        expected_demand = demand_reference.loc[
            demand_reference["scenario_id"] == scenario_id
        ]

        compare_dataframes(
            actual_demand,
            expected_demand,
            ["sku_id", "date"]
        )

        print(f"{scenario_id} demand: PASSED")

        actual_lead_times = generate_scenario_lead_times(
            sku_df,
            scenario_id,
            replication_id
        )

        expected_lead_times = lead_time_reference.loc[
            lead_time_reference["scenario_id"] == scenario_id
        ]

        compare_dataframes(
            actual_lead_times,
            expected_lead_times,
            ["sku_id", "order_date"]
        )

        print(f"{scenario_id} lead times: PASSED")

    print("\nALL DATA GENERATION REGRESSION TESTS PASSED.")


if __name__ == "__main__":
    main()