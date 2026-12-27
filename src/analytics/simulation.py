import numpy as np
import pandas as pd

from .inventory import (
    create_empty_pending_orders,
    process_daily_inventory,
    get_pending_order_information,
    process_daily_order_and_cost
)


# Bir günlük stok simülasyonunu gerçekleştirir.
def simulate_policy_day(
    inventory_df,
    pending_orders_df,
    scenario_id,
    replication_id,
    sku_id,
    current_date,
    daily_demand,
    order_policy,
    penalty_multiplier,
    context
):

    # Teslimat, miat kontrolü ve FEFO işlemleri
    (
        remaining_inventory_df,
        remaining_orders_df,
        daily_record

    ) = process_daily_inventory(
        inventory_df=inventory_df,
        pending_orders_df=pending_orders_df,
        scenario_id=scenario_id,
        sku_id=sku_id,
        current_date=current_date,
        daily_demand=daily_demand,
        context=context
    )

    # Gerçekleşecek teslimat tarihlerini gizler.
    visible_pending_orders_df = (
        get_pending_order_information(
            remaining_orders_df
        )
    )

    # Seçilen sipariş politikası karar verir.
    ordered_quantity = order_policy(
        scenario_id=scenario_id,
        replication_id=replication_id,
        sku_id=sku_id,
        current_date=current_date,
        inventory_df=remaining_inventory_df.copy(),
        pending_orders_df=visible_pending_orders_df
    )

    assert isinstance(
        ordered_quantity,
        (int, np.integer)
    )

    assert ordered_quantity >= 0

    # Sipariş oluşturma ve maliyet hesaplama
    (
        updated_pending_orders_df,
        updated_daily_record

    ) = process_daily_order_and_cost(
        pending_orders_df=remaining_orders_df,
        daily_record=daily_record,
        replication_id=replication_id,
        ordered_quantity=ordered_quantity,
        penalty_multiplier=penalty_multiplier,
        context=context
    )

    return (
        remaining_inventory_df,
        updated_pending_orders_df,
        updated_daily_record
    )


# Seçilen politika ile stok simülasyonunu çalıştırır.
def run_inventory_simulation(
    scenario_id,
    replication_id,
    sku_id,
    demand_df,
    initial_lots_df,
    order_policy,
    policy_name,
    model_name,
    penalty_multiplier,
    context
):

    inventory_df = initial_lots_df.copy()

    pending_orders_df = (
        create_empty_pending_orders()
    )

    demand_df = demand_df.copy()

    demand_df["date"] = pd.to_datetime(
        demand_df["date"]
    )

    demand_df = (
        demand_df.sort_values("date")
        .reset_index(drop=True)
    )

    # Girdi kontrolleri
    assert not demand_df.empty

    assert demand_df["sku_id"].eq(sku_id).all()

    if "scenario_id" in demand_df.columns:
        assert demand_df["scenario_id"].eq(
            scenario_id
        ).all()

    if "replication_id" in demand_df.columns:
        assert demand_df["replication_id"].eq(
            replication_id
        ).all()

    assert inventory_df["sku_id"].eq(sku_id).all()

    assert not demand_df["date"].duplicated().any()

    assert pd.DatetimeIndex(
        demand_df["date"]
    ).equals(
        pd.date_range(
            start=demand_df["date"].iloc[0],
            periods=len(demand_df),
            freq="D"
        )
    )

    assert np.isfinite(
        demand_df["daily_demand"].to_numpy()
    ).all()

    assert (
        demand_df["daily_demand"] >= 0
    ).all()

    assert (
        demand_df["daily_demand"] % 1 == 0
    ).all()

    daily_records = []

    # Günlük stok simülasyonu
    for row in demand_df.itertuples(index=False):

        (
            inventory_df,
            pending_orders_df,
            daily_record

        ) = simulate_policy_day(
            inventory_df=inventory_df,
            pending_orders_df=pending_orders_df,
            scenario_id=scenario_id,
            replication_id=replication_id,
            sku_id=sku_id,
            current_date=row.date,
            daily_demand=int(row.daily_demand),
            order_policy=order_policy,
            penalty_multiplier=penalty_multiplier,
            context=context
        )

        daily_record["model"] = model_name

        daily_record["policy"] = policy_name

        daily_record["penalty_multiplier"] = (
            penalty_multiplier
        )

        daily_records.append(daily_record)

    daily_results_df = pd.DataFrame(
        daily_records
    )

    return (
        daily_results_df,
        inventory_df,
        pending_orders_df
    )
