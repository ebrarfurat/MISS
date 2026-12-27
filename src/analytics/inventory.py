import numpy as np
import pandas as pd

from .fefo import consume_fefo


# Deneye ait ürün ve tedarik bilgilerini saklar.
class InventoryContext:

    def __init__(
        self,
        scenario_sku_df,
        scenario_lead_time_df
    ):

        self.cost_lookup = scenario_sku_df.set_index(
            ["scenario_id", "sku_id"],
            verify_integrity=True
        ).copy()

        self.shelf_life_lookup = (
            self.cost_lookup["shelf_life_days"]
        )

        lead_time_df = scenario_lead_time_df.copy()

        lead_time_df["order_date"] = pd.to_datetime(
            lead_time_df["order_date"]
        )

        self.simulation_lead_time_lookup = (
            lead_time_df.set_index(
                [
                    "scenario_id",
                    "replication_id",
                    "sku_id",
                    "order_date"
                ],
                verify_integrity=True
            )["actual_lead_time"]
        )


# Boş bekleyen sipariş tablosunu oluşturur.
def create_empty_pending_orders():

    return pd.DataFrame({
        "sku_id": pd.Series(dtype="object"),
        "order_id": pd.Series(dtype="object"),
        "order_date": pd.Series(dtype="datetime64[ns]"),
        "arrival_date": pd.Series(dtype="datetime64[ns]"),
        "quantity": pd.Series(dtype="int64")
    })


# Gerçekleşen tedarik süresine göre sipariş oluşturur.
def create_order(
    scenario_id,
    replication_id,
    sku_id,
    order_id,
    order_date,
    quantity,
    context
):

    assert isinstance(quantity, (int, np.integer))
    assert quantity > 0

    order_date = pd.Timestamp(order_date)

    actual_lead_time = int(
        context.simulation_lead_time_lookup.loc[
            (
                scenario_id,
                replication_id,
                sku_id,
                order_date
            )
        ]
    )

    assert actual_lead_time >= 1

    arrival_date = (
        order_date
        + pd.Timedelta(days=actual_lead_time)
    )

    return {
        "sku_id": sku_id,
        "order_id": order_id,
        "order_date": order_date,
        "arrival_date": arrival_date,
        "quantity": quantity
    }


# Yeni siparişi bekleyen siparişlere ekler.
def add_pending_order(pending_orders_df, order):

    assert order["order_id"] not in (
        pending_orders_df["order_id"].values
    )

    order_df = pd.DataFrame([order])

    if pending_orders_df.empty:
        return order_df

    return pd.concat(
        [pending_orders_df, order_df],
        ignore_index=True
    )


# Teslim edilen ve bekleyen siparişleri ayırır.
def split_pending_orders(
    pending_orders_df,
    current_date
):

    current_date = pd.Timestamp(current_date)

    arrival_mask = (
        pending_orders_df["arrival_date"]
        <= current_date
    )

    arrived_orders_df = (
        pending_orders_df.loc[arrival_mask]
        .copy()
        .reset_index(drop=True)
    )

    remaining_orders_df = (
        pending_orders_df.loc[~arrival_mask]
        .copy()
        .reset_index(drop=True)
    )

    return arrived_orders_df, remaining_orders_df


# Teslim edilen siparişleri stok lotlarına dönüştürür.
def convert_orders_to_lots(
    arrived_orders_df,
    scenario_id,
    context
):

    new_lots = []

    for order in arrived_orders_df.itertuples(
        index=False
    ):

        shelf_life_days = int(
            context.shelf_life_lookup.loc[
                (scenario_id, order.sku_id)
            ]
        )

        expiry_date = (
            order.arrival_date
            + pd.Timedelta(
                days=shelf_life_days - 1
            )
        )

        new_lots.append({
            "sku_id": order.sku_id,
            "lot_id": order.order_id,
            "quantity": order.quantity,
            "arrival_date": order.arrival_date,
            "expiry_date": expiry_date
        })

    return pd.DataFrame(
        new_lots,
        columns=[
            "sku_id",
            "lot_id",
            "quantity",
            "arrival_date",
            "expiry_date"
        ]
    )


# Teslim edilen lotları mevcut stoğa ekler.
def add_delivered_lots(
    inventory_df,
    new_lots_df
):

    if new_lots_df.empty:
        return inventory_df.copy()

    updated_inventory_df = pd.concat(
        [inventory_df, new_lots_df],
        ignore_index=True
    )

    assert not updated_inventory_df.duplicated(
        subset=["sku_id", "lot_id"]
    ).any()

    assert (
        updated_inventory_df["quantity"] > 0
    ).all()

    return updated_inventory_df


# Günlük teslimat işlemlerini gerçekleştirir.
def process_deliveries(
    inventory_df,
    pending_orders_df,
    scenario_id,
    current_date,
    context
):

    arrived_orders_df, remaining_orders_df = (
        split_pending_orders(
            pending_orders_df,
            current_date
        )
    )

    new_lots_df = convert_orders_to_lots(
        arrived_orders_df,
        scenario_id,
        context
    )

    updated_inventory_df = add_delivered_lots(
        inventory_df,
        new_lots_df
    )

    delivered_quantity = int(
        arrived_orders_df["quantity"].sum()
    )

    return (
        updated_inventory_df,
        remaining_orders_df,
        delivered_quantity
    )


# Minimum stok seviyesinin altında kalma cezası.
def calculate_min_stock_shortfall_cost(
    remaining_inventory,
    min_stock_level,
    daily_holding_cost,
    penalty_multiplier
):

    assert remaining_inventory >= 0
    assert min_stock_level >= 0
    assert daily_holding_cost >= 0
    assert penalty_multiplier >= 0

    shortfall = max(
        0,
        min_stock_level - remaining_inventory
    )

    unit_penalty = (
        daily_holding_cost * penalty_multiplier
    )

    shortfall_cost = shortfall * unit_penalty

    return shortfall, shortfall_cost


# Günlük stok maliyetlerini hesaplar.
def calculate_daily_inventory_cost(
    scenario_id,
    sku_id,
    ordered_quantity,
    remaining_inventory,
    unmet_demand,
    expired_quantity,
    penalty_multiplier,
    context
):

    assert ordered_quantity >= 0
    assert remaining_inventory >= 0
    assert unmet_demand >= 0
    assert expired_quantity >= 0

    params = context.cost_lookup.loc[
        (scenario_id, sku_id)
    ]

    purchase_cost = (
        ordered_quantity
        * params["unit_purchase_cost"]
    )

    fixed_order_cost = (
        params["fixed_order_cost"]
        if ordered_quantity > 0 else 0.0
    )

    holding_cost = (
        remaining_inventory
        * params["daily_holding_cost"]
    )

    stockout_cost = (
        unmet_demand
        * params["stockout_penalty_cost"]
    )

    disposal_cost = (
        expired_quantity
        * params["disposal_cost"]
    )

    shortfall, shortfall_cost = (
        calculate_min_stock_shortfall_cost(
            remaining_inventory,
            params["min_stock_level"],
            params["daily_holding_cost"],
            penalty_multiplier
        )
    )

    expiry_loss_cost = (
        expired_quantity
        * params["expiry_loss_cost"]
    )

    total_cost = (
        purchase_cost
        + fixed_order_cost
        + holding_cost
        + stockout_cost
        + disposal_cost
        + shortfall_cost
    )

    return {
        "purchase_cost": purchase_cost,
        "fixed_order_cost": fixed_order_cost,
        "holding_cost": holding_cost,
        "stockout_cost": stockout_cost,
        "disposal_cost": disposal_cost,
        "min_stock_shortfall": shortfall,
        "min_stock_shortfall_cost": shortfall_cost,
        "expiry_loss_cost": expiry_loss_cost,
        "total_cost": total_cost
    }


# Günlük stok miktarı dengesini kontrol eder.
def verify_daily_inventory_balance(
    initial_quantity,
    delivered_quantity,
    fulfilled_demand,
    expired_quantity,
    remaining_quantity
):

    assert initial_quantity >= 0
    assert delivered_quantity >= 0
    assert fulfilled_demand >= 0
    assert expired_quantity >= 0
    assert remaining_quantity >= 0

    assert (
        initial_quantity + delivered_quantity
        ==
        fulfilled_demand
        + expired_quantity
        + remaining_quantity
    ), "Inventory balance violation."


# Teslimat, miat kontrolü ve talep karşılama işlemleri.
def process_daily_inventory(
    inventory_df,
    pending_orders_df,
    scenario_id,
    sku_id,
    current_date,
    daily_demand,
    context
):

    current_date = pd.Timestamp(current_date)

    assert inventory_df["sku_id"].eq(sku_id).all()
    assert pending_orders_df["sku_id"].eq(sku_id).all()

    assert (
        inventory_df["arrival_date"] <= current_date
    ).all()

    initial_quantity = int(
        inventory_df["quantity"].sum()
    )

    (
        updated_inventory_df,
        remaining_orders_df,
        delivered_quantity

    ) = process_deliveries(
        inventory_df,
        pending_orders_df,
        scenario_id,
        current_date,
        context
    )

    (
        remaining_inventory_df,
        fulfilled_demand,
        unmet_demand,
        expired_quantity

    ) = consume_fefo(
        updated_inventory_df,
        daily_demand,
        current_date
    )

    remaining_quantity = int(
        remaining_inventory_df["quantity"].sum()
    )

    verify_daily_inventory_balance(
        initial_quantity,
        delivered_quantity,
        fulfilled_demand,
        expired_quantity,
        remaining_quantity
    )

    assert daily_demand == (
        fulfilled_demand + unmet_demand
    )

    daily_record = {
        "scenario_id": scenario_id,
        "sku_id": sku_id,
        "date": current_date,
        "initial_inventory": initial_quantity,
        "delivered_quantity": delivered_quantity,
        "daily_demand": daily_demand,
        "fulfilled_demand": fulfilled_demand,
        "unmet_demand": unmet_demand,
        "expired_quantity": expired_quantity,
        "remaining_inventory": remaining_quantity
    }

    return (
        remaining_inventory_df,
        remaining_orders_df,
        daily_record
    )


# Karar mekanizmasının görebileceği sipariş bilgileri.
def get_pending_order_information(
    pending_orders_df
):

    return pending_orders_df[
        [
            "sku_id",
            "order_id",
            "order_date",
            "quantity"
        ]
    ].copy()


# Günlük sipariş kararını ve maliyetleri işler.
def process_daily_order_and_cost(
    pending_orders_df,
    daily_record,
    replication_id,
    ordered_quantity,
    penalty_multiplier,
    context
):

    assert isinstance(
        ordered_quantity,
        (int, np.integer)
    )

    assert ordered_quantity >= 0

    scenario_id = daily_record["scenario_id"]
    sku_id = daily_record["sku_id"]
    current_date = daily_record["date"]

    updated_pending_orders_df = (
        pending_orders_df.copy()
    )

    if ordered_quantity > 0:

        order_id = (
            f"{scenario_id}_"
            f"{replication_id}_"
            f"{sku_id}_"
            f"{current_date:%Y%m%d}"
        )

        order = create_order(
            scenario_id=scenario_id,
            replication_id=replication_id,
            sku_id=sku_id,
            order_id=order_id,
            order_date=current_date,
            quantity=ordered_quantity,
            context=context
        )

        updated_pending_orders_df = (
            add_pending_order(
                updated_pending_orders_df,
                order
            )
        )

    daily_cost = calculate_daily_inventory_cost(
        scenario_id=scenario_id,
        sku_id=sku_id,
        ordered_quantity=ordered_quantity,
        remaining_inventory=daily_record[
            "remaining_inventory"
        ],
        unmet_demand=daily_record[
            "unmet_demand"
        ],
        expired_quantity=daily_record[
            "expired_quantity"
        ],
        penalty_multiplier=penalty_multiplier,
        context=context
    )

    updated_daily_record = {
        **daily_record,
        "replication_id": replication_id,
        "ordered_quantity": ordered_quantity,
        "pending_quantity": int(
            updated_pending_orders_df[
                "quantity"
            ].sum()
        ),
        **daily_cost
    }

    return (
        updated_pending_orders_df,
        updated_daily_record
    )