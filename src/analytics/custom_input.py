import math
import re

import pandas as pd

from .config import TEST_START, SCENARIO_IDS


# Sayısal parametreleri doğrular.
def validate_number(value, name, minimum, maximum):

    if isinstance(value, bool):
        raise ValueError(f"Invalid parameter: {name}")

    if not isinstance(value, (int, float)):
        raise ValueError(f"Invalid parameter: {name}")

    if not math.isfinite(value):
        raise ValueError(f"Invalid parameter: {name}")

    if not minimum <= value <= maximum:
        raise ValueError(f"Parameter out of range: {name}")

    return float(value)


# Tam sayı parametrelerini doğrular.
def validate_integer(value, name, minimum, maximum):

    if type(value) is not int:
        raise ValueError(f"Invalid integer: {name}")

    if not minimum <= value <= maximum:
        raise ValueError(f"Parameter out of range: {name}")

    return value


# Metinsel parametreleri doğrular.
def validate_text(value, name, maximum_length):

    if not isinstance(value, str):
        raise ValueError(f"Invalid text: {name}")

    value = value.strip()

    if not value or len(value) > maximum_length:
        raise ValueError(f"Invalid text: {name}")

    return value


# Kullanıcı ürününü mevcut SKU veri yapısına dönüştürür.
def prepare_custom_sku(product):

    sku_id = validate_text(
        product["sku_id"], "sku_id", 50
    )

    if not re.fullmatch(r"USR_[a-fA-F0-9]{32}", sku_id):
        raise ValueError("Invalid custom SKU identifier.")

    parameters = {
        "sku_id": sku_id,

        "demand_profile": validate_text(
            product["demand_profile"],
            "demand_profile", 50
        ),

        "mean_daily_demand": validate_number(
            product["mean_daily_demand"],
            "mean_daily_demand", 0.1, 1000
        ),

        "k": validate_number(
            product["k"], "k", 0.1, 10000
        ),

        "seasonality_amplitude": validate_number(
            product["seasonality_amplitude"],
            "seasonality_amplitude", 0, 0.99
        ),

        "nominal_lead_time": validate_integer(
            product["nominal_lead_time"],
            "nominal_lead_time", 1, 30
        ),

        "shelf_life_class": validate_text(
            product["shelf_life_class"],
            "shelf_life_class", 50
        ),

        "shelf_life_days": validate_integer(
            product["shelf_life_days"],
            "shelf_life_days", 30, 3650
        ),

        "cost_class": validate_text(
            product["cost_class"],
            "cost_class", 50
        ),

        "unit_purchase_cost": validate_number(
            product["unit_purchase_cost"],
            "unit_purchase_cost", 0.01, 100000
        ),

        "annual_holding_rate": validate_number(
            product["annual_holding_rate"],
            "annual_holding_rate", 0, 1
        ),

        "fixed_order_cost": validate_number(
            product["fixed_order_cost"],
            "fixed_order_cost", 0, 100000
        ),

        "disposal_rate": validate_number(
            product["disposal_rate"],
            "disposal_rate", 0, 1
        ),

        "criticality": validate_text(
            product["criticality"],
            "criticality", 50
        ),

        "stockout_penalty_multiplier": validate_number(
            product["stockout_penalty_multiplier"],
            "stockout_penalty_multiplier", 0, 100
        ),

        "min_stock_days": validate_integer(
            product["min_stock_days"],
            "min_stock_days", 0, 30
        )
    }

    # Mevcut maliyet hesaplamalarından türetilen parametreler
    unit_cost = parameters["unit_purchase_cost"]

    parameters["daily_holding_cost"] = round(
        unit_cost * parameters["annual_holding_rate"] / 365,
        6
    )

    parameters["disposal_cost"] = round(
        unit_cost * parameters["disposal_rate"],
        6
    )

    parameters["expiry_loss_cost"] = round(
        unit_cost + parameters["disposal_cost"],
        6
    )

    parameters["stockout_penalty_cost"] = round(
        unit_cost * parameters["stockout_penalty_multiplier"],
        4
    )

    parameters["min_stock_level"] = math.ceil(
        parameters["mean_daily_demand"]
        * parameters["min_stock_days"]
    )

    return pd.DataFrame([parameters])


# Kullanıcı lotlarını mevcut FEFO veri yapısına dönüştürür.
def prepare_custom_inventory(lots, sku_id, scenario_id):

    if scenario_id not in SCENARIO_IDS:
        raise ValueError("Invalid scenario.")

    if not isinstance(lots, list):
        raise ValueError("Inventory lots must be a list.")

    records = []
    lot_ids = set()

    for lot in lots:

        if lot["scenario_id"] != scenario_id:
            raise ValueError("Inventory scenario mismatch.")

        lot_id = validate_text(
            lot["lot_id"], "lot_id", 100
        )

        if lot_id in lot_ids:
            raise ValueError("Duplicate lot identifier.")

        lot_ids.add(lot_id)

        quantity = validate_integer(
            lot["quantity"], "quantity", 0, 1000000
        )

        arrival_date = pd.to_datetime(
            lot["arrival_date"],
            format="%Y-%m-%d",
            errors="raise"
        )

        expiry_date = pd.to_datetime(
            lot["expiry_date"],
            format="%Y-%m-%d",
            errors="raise"
        )

        if pd.isna(arrival_date) or pd.isna(expiry_date):
            raise ValueError("Missing inventory date.")

        if expiry_date < arrival_date:
            raise ValueError("Invalid expiry date.")

        # Başlangıç stoğu, simülasyon başladığında mevcut olmalıdır.
        if arrival_date > pd.Timestamp(TEST_START):
            raise ValueError(
                "Initial inventory cannot arrive after "
                "the simulation start date."
            )

        # Sıfır miktarlı lotları simülasyona dahil etmez.
        if quantity == 0:
            continue

        records.append({
            "sku_id": sku_id,
            "lot_id": lot_id,
            "quantity": quantity,
            "arrival_date": arrival_date,
            "expiry_date": expiry_date
        })

    inventory_df = pd.DataFrame(
        records,
        columns=[
            "sku_id",
            "lot_id",
            "quantity",
            "arrival_date",
            "expiry_date"
        ]
    )

    inventory_df = inventory_df.astype({
        "sku_id": "object",
        "lot_id": "object",
        "quantity": "int64",
        "arrival_date": "datetime64[ns]",
        "expiry_date": "datetime64[ns]"
    })

    if inventory_df["quantity"].sum() > 1000000:
        raise ValueError("Initial inventory is too large.")

    return inventory_df.reset_index(drop=True)


# Kullanıcı ürününü ve lotlarını birlikte hazırlar.
def prepare_custom_input(payload, scenario_id):

    sku_df = prepare_custom_sku(
        payload["product"]
    )

    sku_id = sku_df.iloc[0]["sku_id"]

    inventory_df = prepare_custom_inventory(
        payload["lots"],
        sku_id,
        scenario_id
    )

    return sku_df, inventory_df