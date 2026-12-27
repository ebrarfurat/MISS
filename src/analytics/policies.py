from functools import partial

from .optimization import (
    create_weekly_mip_order_policy,
    DEFAULT_PENALTY_MULTIPLIER
)

from .config import (
    RESULTS_DIR,
    LIVE_FORECAST_MODEL
)

import pandas as pd


# Mevcut stok ve bekleyen siparişlerin toplamını hesaplar.
def calculate_inventory_position(
    inventory_df,
    pending_orders_df
):

    on_hand_quantity = int(
        inventory_df["quantity"].sum()
    )

    pending_quantity = int(
        pending_orders_df["quantity"].sum()
    )

    return on_hand_quantity + pending_quantity


# Basit sipariş kuralına göre sipariş miktarını hesaplar.
def calculate_reorder_quantity(
    inventory_position,
    reorder_point,
    target_stock_level
):

    assert inventory_position >= 0
    assert reorder_point >= 0
    assert target_stock_level >= reorder_point

    if inventory_position < reorder_point:

        return int(
            target_stock_level - inventory_position
        )

    return 0


# Basit sipariş politikasını uygular.
def simple_reorder_policy(
    scenario_id,
    replication_id,
    sku_id,
    current_date,
    inventory_df,
    pending_orders_df,
    reorder_point,
    target_stock_level
):

    inventory_position = (
        calculate_inventory_position(
            inventory_df,
            pending_orders_df
        )
    )

    return calculate_reorder_quantity(
        inventory_position,
        reorder_point,
        target_stock_level
    )


# Doğrulama döneminde seçilen politika parametrelerini okur.
def load_final_policy_parameters():

    file_path = (
        RESULTS_DIR
        / "policy_comparison"
        / "validation"
        / "final_policy_parameters.csv"
    )

    policy_df = pd.read_csv(file_path)

    return policy_df.set_index(
        ["scenario_id", "sku_id"],
        verify_integrity=True
    )


# Belirli ürün ve senaryo için basit sipariş politikası oluşturur.
def create_simple_reorder_policy(
    scenario_id,
    sku_id,
    policy_lookup
):

    parameters = policy_lookup.loc[
        (scenario_id, sku_id)
    ]

    reorder_point = int(
        parameters["reorder_point"]
    )

    target_stock_level = int(
        parameters["target_stock_level"]
    )

    if target_stock_level < reorder_point:
        raise ValueError(
            "Invalid reorder policy parameters."
        )

    return partial(
        simple_reorder_policy,
        reorder_point=reorder_point,
        target_stock_level=target_stock_level
    )


# Canlı ARIMA tahminlerini kullanan haftalık MIP politikası.
def create_mip_policy(
    forecast_provider,
    parameter_lookup,
    penalty_multiplier=DEFAULT_PENALTY_MULTIPLIER
):

    return create_weekly_mip_order_policy(
        model_name=LIVE_FORECAST_MODEL,
        penalty_multiplier=penalty_multiplier,
        forecast_provider=forecast_provider,
        parameter_lookup=parameter_lookup
    )