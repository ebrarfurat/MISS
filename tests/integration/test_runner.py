import json

import numpy as np
import pandas as pd

from src.analytics.config import RESULTS_DIR

from src.analytics.runner import (
    run_analysis,
    make_json_safe
)


# Karşılaştırılacak günlük stok ve maliyet göstergeleri
COMPARISON_COLUMNS = [
    "initial_inventory",
    "delivered_quantity",
    "daily_demand",
    "fulfilled_demand",
    "unmet_demand",
    "expired_quantity",
    "remaining_inventory",
    "ordered_quantity",
    "pending_quantity",
    "purchase_cost",
    "fixed_order_cost",
    "holding_cost",
    "stockout_cost",
    "disposal_cost",
    "min_stock_shortfall",
    "min_stock_shortfall_cost",
    "expiry_loss_cost",
    "total_cost"
]


# Kayıtlı bilimsel sonuç dosyasını bulur.
def find_reference_file(filename):

    paths = list(
        RESULTS_DIR.rglob(filename)
    )

    if len(paths) != 1:

        raise ValueError(
            f"Expected one reference file: "
            f"{filename}, found {len(paths)}"
        )

    return paths[0]


# Yalnızca karşılaştırılacak deney kayıtlarını okur.
def load_reference_results(
    file_path,
    scenario_id,
    sku_id,
    replication_id,
    simulation_days
):

    records = []

    end_date = (
        pd.Timestamp("2025-01-01")
        + pd.Timedelta(days=simulation_days - 1)
    )

    required_columns = [
        "scenario_id",
        "sku_id",
        "replication_id",
        "model",
        "date",
        *COMPARISON_COLUMNS
    ]

    for chunk in pd.read_csv(
        file_path,
        usecols=required_columns,
        parse_dates=["date"],
        chunksize=50000
    ):

        mask = (
            (chunk["scenario_id"] == scenario_id)
            & (chunk["sku_id"] == sku_id)
            & (
                chunk["replication_id"]
                == replication_id
            )
            & (chunk["model"] == "ARIMA")
            & chunk["date"].between(
                "2025-01-01",
                end_date
            )
        )

        selected = chunk.loc[mask]

        if not selected.empty:
            records.append(selected.copy())

    if not records:

        raise ValueError(
            "Reference results not found."
        )

    result_df = pd.concat(
        records,
        ignore_index=True
    )

    result_df = (
        result_df.sort_values("date")
        .reset_index(drop=True)
    )

    assert len(result_df) == simulation_days

    assert not result_df["date"].duplicated().any()

    return result_df


# Yeni ve kayıtlı günlük sonuçları karşılaştırır.
def compare_daily_results(
    actual_records,
    reference_df,
    policy_name
):

    actual_df = pd.DataFrame(actual_records)

    actual_df["date"] = pd.to_datetime(
        actual_df["date"]
    )

    actual_df = (
        actual_df.sort_values("date")
        .reset_index(drop=True)
    )

    assert len(actual_df) == len(reference_df)

    np.testing.assert_array_equal(
        actual_df["date"].to_numpy(),
        reference_df["date"].to_numpy()
    )

    differences = []

    for column in COMPARISON_COLUMNS:

        actual_values = actual_df[
            column
        ].to_numpy(dtype=float)

        reference_values = reference_df[
            column
        ].to_numpy(dtype=float)

        maximum_difference = float(
            np.max(
                np.abs(
                    actual_values - reference_values
                )
            )
        )

        matches = np.allclose(
            actual_values,
            reference_values,
            rtol=1e-8,
            atol=1e-6
        )

        differences.append({
            "metric": column,
            "maximum_difference": maximum_difference,
            "matches": matches
        })

    comparison_df = pd.DataFrame(
        differences
    )

    print(f"\n{policy_name} regression comparison")

    print(
        comparison_df.to_string(index=False)
    )

    return bool(
        comparison_df["matches"].all()
    )


def main():

    scenario_id = "S1"
    sku_id = "SKU_01"
    replication_id = 1
    simulation_days = 14

    # 1. Analitik motorun uçtan uca çalıştırılması
    result = run_analysis(
        scenario_id=scenario_id,
        sku_id=sku_id,
        replication_id=replication_id,
        simulation_days=simulation_days
    )

    assert result["success"] is True

    print("Runner execution: PASSED")

    # 2. JSON formatının doğrulanması
    json_text = json.dumps(
        make_json_safe(result),
        allow_nan=False
    )

    decoded = json.loads(json_text)

    assert decoded["success"] is True

    assert len(decoded["forecast"]) == 14

    assert len(
        decoded["simple_reorder"]["daily_results"]
    ) == simulation_days

    assert len(
        decoded["weekly_mip"]["daily_results"]
    ) == simulation_days

    assert len(
        decoded["weekly_mip"]["planning_records"]
    ) == 2

    print("JSON serialization: PASSED")

    # 3. Kayıtlı bilimsel sonuç dosyaları
    simple_file = find_reference_file(
        "final_simple_daily_results.csv"
    )

    mip_file = find_reference_file(
        "final_daily_results.csv"
    )

    simple_reference = load_reference_results(
        simple_file,
        scenario_id,
        sku_id,
        replication_id,
        simulation_days
    )

    mip_reference = load_reference_results(
        mip_file,
        scenario_id,
        sku_id,
        replication_id,
        simulation_days
    )

    print("Reference results loaded: PASSED")

    # 4. Basit sipariş politikası regresyon testi
    simple_passed = compare_daily_results(
        result["simple_reorder"]["daily_results"],
        simple_reference,
        "Simple Reorder"
    )

    # 5. Haftalık MIP regresyon testi
    mip_passed = compare_daily_results(
        result["weekly_mip"]["daily_results"],
        mip_reference,
        "Weekly MIP"
    )

    print("\nREGRESSION SUMMARY")

    print(
        "Simple Reorder:",
        "PASSED" if simple_passed else "FAILED"
    )

    print(
        "Weekly MIP:",
        "PASSED" if mip_passed else "FAILED"
    )

    assert simple_passed and mip_passed, (
        "Regression differences detected."
    )

    print(
        "\nALL RUNNER REGRESSION TESTS PASSED."
    )


if __name__ == "__main__":
    main()