import numpy as np
import pandas as pd


# Lotları son kullanma tarihine göre sıralar.
def sort_lots_fefo(lots_df):

    return lots_df.sort_values(
        by=["expiry_date", "lot_id"]
    ).reset_index(drop=True)


# Miadı geçmiş ürünleri stoktan çıkarır.
def remove_expired_lots(
    lots_df,
    current_date
):

    current_date = pd.Timestamp(current_date)

    expired_mask = (
        lots_df["expiry_date"] < current_date
    )

    expired_quantity = int(
        lots_df.loc[
            expired_mask, "quantity"
        ].sum()
    )

    active_lots_df = lots_df.loc[
        ~expired_mask
    ].copy().reset_index(drop=True)

    return active_lots_df, expired_quantity


# Talebi FEFO kuralına göre karşılar.
def consume_fefo(
    lots_df,
    demand,
    current_date
):

    assert isinstance(
        demand, (int, np.integer)
    )

    assert demand >= 0

    assert lots_df["sku_id"].nunique() <= 1

    active_lots_df, expired_quantity = (
        remove_expired_lots(
            lots_df,
            current_date
        )
    )

    remaining_lots_df = sort_lots_fefo(
        active_lots_df
    )

    remaining_demand = demand

    for index in remaining_lots_df.index:

        if remaining_demand == 0:
            break

        available_quantity = int(
            remaining_lots_df.at[
                index, "quantity"
            ]
        )

        consumed_quantity = min(
            available_quantity,
            remaining_demand
        )

        remaining_lots_df.at[
            index, "quantity"
        ] -= consumed_quantity

        remaining_demand -= consumed_quantity

    fulfilled_demand = (
        demand - remaining_demand
    )

    remaining_lots_df = remaining_lots_df.loc[
        remaining_lots_df["quantity"] > 0
    ].reset_index(drop=True)

    return (
        remaining_lots_df,
        fulfilled_demand,
        remaining_demand,
        expired_quantity
    )