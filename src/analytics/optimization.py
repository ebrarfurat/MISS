"""Miat duyarlı haftalık MIP optimizasyonu.
Kaynak: 05_inventory_simulation.ipynb ve nihai Kaggle worker kodu.
Matematiksel çekirdek korunur; global lookup yerine açık parametreler kullanılır.
"""
import time

import numpy as np
import pandas as pd
from ortools.linear_solver import pywraplp

from .config import FORECAST_HORIZON, LIVE_FORECAST_MODEL
from .forecasting import (
    generate_forecast_schedule, generate_sku_forecast, get_forecast_source
)

MIP_PLANNING_HORIZON = FORECAST_HORIZON
FORECAST_EXTENSION_WINDOW = 7
MIP_REPLANNING_INTERVAL_DAYS = 7
MIP_PRIMARY_TIME_LIMIT_MS = 1000
MIP_RETRY_TIME_LIMIT_MS = 2000
DEFAULT_PENALTY_MULTIPLIER = 10.0

mip_status_names = {
    pywraplp.Solver.OPTIMAL: "OPTIMAL",
    pywraplp.Solver.FEASIBLE: "FEASIBLE",
    pywraplp.Solver.INFEASIBLE: "INFEASIBLE",
    pywraplp.Solver.UNBOUNDED: "UNBOUNDED",
    pywraplp.Solver.ABNORMAL: "ABNORMAL",
    pywraplp.Solver.NOT_SOLVED: "NOT_SOLVED",
}



# Kaynak: 05_inventory_simulation, hücre 207.
def extend_planning_forecast(
    forecast_values,
    required_days
):

    forecast_values = np.asarray(
        forecast_values,
        dtype=float
    )

    assert forecast_values.ndim == 1
    assert len(forecast_values) > 0
    assert np.isfinite(forecast_values).all()
    assert (forecast_values >= 0).all()
    assert required_days > 0

    if len(forecast_values) >= required_days:
        return forecast_values[:required_days].copy()

    extension_value = forecast_values[
        -FORECAST_EXTENSION_WINDOW:
    ].mean()

    missing_days = required_days - len(forecast_values)

    extended_forecast = np.concatenate([
        forecast_values,
        np.full(missing_days, extension_value)
    ])

    return extended_forecast


# Kaynak: 05_inventory_simulation, hücre 232.
def prepare_mip_existing_lots(
    inventory_df,
    current_date
):

    current_date = pd.Timestamp(current_date)

    existing_lots_df = inventory_df.copy()

    existing_lots_df = existing_lots_df.loc[
        (existing_lots_df["quantity"] > 0)
        &
        (existing_lots_df["expiry_date"] >= current_date)
    ].copy()

    existing_lots_df = existing_lots_df.sort_values(
        ["expiry_date", "lot_id"]
    ).reset_index(drop=True)

    return existing_lots_df


# Kaynak: 05_inventory_simulation, hücre 234.
def prepare_mip_pending_orders(
    pending_orders_df,
    scenario_id,
    sku_id,
    current_date,
    parameter_lookup
):

    current_date = pd.Timestamp(current_date)

    nominal_lead_time = int(
        parameter_lookup.loc[
            (scenario_id, sku_id),
            "nominal_lead_time"
        ]
    )

    planned_orders_df = pending_orders_df[[
        "sku_id",
        "order_id",
        "order_date",
        "quantity"
    ]].copy()

    planned_orders_df["expected_arrival_date"] = (
        planned_orders_df["order_date"]
        + pd.Timedelta(days=nominal_lead_time)
    )

    earliest_arrival = (
        current_date + pd.Timedelta(days=1)
    )

    planned_orders_df["expected_arrival_date"] = (
        planned_orders_df["expected_arrival_date"]
        .clip(lower=earliest_arrival)
    )

    return planned_orders_df


# Kaynak: 05_inventory_simulation, hücre 571.
def get_weekly_mip_planning_days(
    scenario_id,
    sku_id,
    parameter_lookup
):

    parameters = parameter_lookup.loc[
        (scenario_id, sku_id)
    ]

    nominal_lead_time = int(
        parameters["nominal_lead_time"]
    )

    return max(
        MIP_PLANNING_HORIZON,
        nominal_lead_time
        + MIP_REPLANNING_INTERVAL_DAYS - 1
    )


# Kaynak: 05_inventory_simulation, hücre 305.
def prepare_mip_order_schedule(
    current_date,
    planning_dates,
    nominal_lead_time,
    shelf_life_days
):

    current_date = pd.Timestamp(current_date)

    order_dates = pd.date_range(
        start=current_date,
        end=(
            planning_dates.max()
            - pd.Timedelta(days=nominal_lead_time)
        ),
        freq="D"
    )

    order_schedule_df = pd.DataFrame({
        "order_date": order_dates
    })

    order_schedule_df["expected_arrival_date"] = (
        order_schedule_df["order_date"]
        + pd.Timedelta(days=nominal_lead_time)
    )

    order_schedule_df["expiry_date"] = (
        order_schedule_df["expected_arrival_date"]
        + pd.Timedelta(days=shelf_life_days - 1)
    )

    return order_schedule_df


# Kaynak: 05_inventory_simulation, hücre 303.
def prepare_mip_lots(
    existing_lots_df,
    pending_orders_df,
    order_schedule_df,
    shelf_life_days
):

    lot_records = []

    for lot in existing_lots_df.itertuples(index=False):

        lot_records.append({
            "lot_id": lot.lot_id,
            "lot_type": "existing",
            "arrival_date": lot.arrival_date,
            "expiry_date": lot.expiry_date,
            "fixed_quantity": int(lot.quantity),
            "order_date": pd.NaT
        })

    for order in pending_orders_df.itertuples(index=False):

        lot_records.append({
            "lot_id": order.order_id,
            "lot_type": "pending",
            "arrival_date": order.expected_arrival_date,
            "expiry_date": (
                order.expected_arrival_date
                + pd.Timedelta(days=shelf_life_days - 1)
            ),
            "fixed_quantity": int(order.quantity),
            "order_date": order.order_date
        })

    for order in order_schedule_df.itertuples(index=False):

        lot_records.append({
            "lot_id": (
                f"PLAN_{order.order_date.strftime('%Y%m%d')}"
            ),
            "lot_type": "planned",
            "arrival_date": order.expected_arrival_date,
            "expiry_date": order.expiry_date,
            "fixed_quantity": 0,
            "order_date": order.order_date
        })

    lots_df = pd.DataFrame(
        lot_records,
        columns=[
            "lot_id",
            "lot_type",
            "arrival_date",
            "expiry_date",
            "fixed_quantity",
            "order_date"
        ]
    )

    lots_df = lots_df.sort_values(
        ["expiry_date", "lot_id"]
    ).reset_index(drop=True)

    assert lots_df["lot_id"].is_unique

    return lots_df


# Kaynak: 05_inventory_simulation, hücre 307.
def get_mip_active_lots(lots_df, planning_dates):

    active_lots = {}

    for date in planning_dates:

        active_lots_df = lots_df.loc[
            (lots_df["arrival_date"] <= date)
            &
            (lots_df["expiry_date"] >= date)
        ].sort_values(
            ["expiry_date", "lot_id"]
        )

        active_lots[date] = (
            active_lots_df["lot_id"].tolist()
        )

    return active_lots


# Kaynak: 05_inventory_simulation, hücre 310.
def calculate_mip_big_m(
    demand_df,
    min_stock_level
):

    total_predicted_demand = float(
        demand_df["predicted_demand"].sum()
    )

    big_m = int(
        np.ceil(total_predicted_demand)
        + min_stock_level
    )

    return big_m


# Kaynak: 05_inventory_simulation, hücre 407.
class SparseMIPVariables(dict):

    def __missing__(self, key):
        return 0


# Kaynak: 05_inventory_simulation, hücre 408.
def create_sparse_mip_variables(
    solver,
    lots_df,
    planning_dates,
    order_dates,
    active_lots,
    big_m
):

    q = {}
    y = {}

    I = SparseMIPVariables()
    x = SparseMIPVariables()
    w = SparseMIPVariables()

    u = {}
    s = {}
    z = {}
    b = {}

    for date in order_dates:

        suffix = date.strftime("%Y%m%d")

        q[date] = solver.IntVar(
            0, big_m, f"q_{suffix}"
        )

        y[date] = solver.BoolVar(
            f"y_{suffix}"
        )

    for lot in lots_df.itertuples(index=False):

        for date in planning_dates:

            key = (lot.lot_id, date)

            suffix = (
                f"{lot.lot_id}_{date.strftime('%Y%m%d')}"
            )

            if lot.arrival_date <= date <= lot.expiry_date:

                I[key] = solver.NumVar(
                    0, solver.infinity(), f"I_{suffix}"
                )

                x[key] = solver.NumVar(
                    0, solver.infinity(), f"x_{suffix}"
                )

            elif (
                date >= lot.arrival_date
                and date > lot.expiry_date
            ):

                w[key] = solver.NumVar(
                    0, solver.infinity(), f"w_{suffix}"
                )

    for date in planning_dates:

        suffix = date.strftime("%Y%m%d")

        u[date] = solver.NumVar(
            0, solver.infinity(), f"u_{suffix}"
        )

        s[date] = solver.NumVar(
            0, solver.infinity(), f"s_{suffix}"
        )

        b[date] = solver.BoolVar(
            f"b_{suffix}"
        )

    for date in planning_dates:

        for lot_id in active_lots[date][1:]:

            suffix = (
                f"{lot_id}_{date.strftime('%Y%m%d')}"
            )

            z[(lot_id, date)] = solver.BoolVar(
                f"z_{suffix}"
            )

    return {
        "q": q,
        "y": y,
        "I": I,
        "x": x,
        "w": w,
        "u": u,
        "s": s,
        "z": z,
        "b": b
    }


# Kaynak: 05_inventory_simulation, hücre 317.
def add_mip_order_constraints(
    solver,
    variables,
    order_dates,
    big_m
):

    q = variables["q"]
    y = variables["y"]

    for date in order_dates:

        solver.Add(
            q[date] <= big_m * y[date]
        )

        solver.Add(
            q[date] >= y[date]
        )


# Kaynak: 05_inventory_simulation, hücre 321.
def get_mip_lot_upper_bounds(
    lots_df,
    big_m
):

    return {
        lot.lot_id: (
            big_m
            if lot.lot_type == "planned"
            else int(lot.fixed_quantity)
        )
        for lot in lots_df.itertuples(index=False)
    }


# Kaynak: 05_inventory_simulation, hücre 413.
def add_sparse_mip_inventory_constraints(
    solver,
    variables,
    lots_df,
    planning_dates
):

    q = variables["q"]
    I = variables["I"]
    x = variables["x"]
    w = variables["w"]

    for lot in lots_df.itertuples(index=False):

        for day_index, date in enumerate(planning_dates):

            key = (lot.lot_id, date)

            if day_index == 0:

                previous_inventory = (
                    lot.fixed_quantity
                    if lot.lot_type == "existing"
                    else 0
                )

            else:

                previous_date = planning_dates[
                    day_index - 1
                ]

                previous_inventory = I[
                    (lot.lot_id, previous_date)
                ]

            incoming_quantity = 0

            if date == lot.arrival_date:

                if lot.lot_type == "pending":

                    incoming_quantity = lot.fixed_quantity

                elif lot.lot_type == "planned":

                    incoming_quantity = q[lot.order_date]

            current_inventory = I[key]
            consumed_quantity = x[key]
            expired_quantity = w[key]

            balance_terms = [
                current_inventory,
                previous_inventory,
                incoming_quantity,
                consumed_quantity,
                expired_quantity
            ]

            if all(
                isinstance(value, (int, float, np.number))
                for value in balance_terms
            ):

                assert np.isclose(
                    current_inventory,
                    previous_inventory
                    + incoming_quantity
                    - consumed_quantity
                    - expired_quantity
                )

                continue

            solver.Add(
                current_inventory
                == previous_inventory
                + incoming_quantity
                - consumed_quantity
                - expired_quantity
            )


# Kaynak: 05_inventory_simulation, hücre 322.
def add_mip_fefo_constraints(
    solver,
    variables,
    planning_dates,
    active_lots,
    lot_upper_bounds,
    demand_lookup
):

    I = variables["I"]
    x = variables["x"]
    z = variables["z"]

    for date in planning_dates:

        active_lot_ids = active_lots[date]

        for position in range(1, len(active_lot_ids)):

            lot_id = active_lot_ids[position]

            key = (lot_id, date)

            earlier_lot_ids = active_lot_ids[:position]

            solver.Add(
                x[key]
                <=
                float(demand_lookup[date]) * z[key]
            )

            earlier_inventory = solver.Sum([
                I[(earlier_id, date)]
                for earlier_id in earlier_lot_ids
            ])

            earlier_upper_bound = sum(
                lot_upper_bounds[earlier_id]
                for earlier_id in earlier_lot_ids
            )

            solver.Add(
                earlier_inventory
                <=
                earlier_upper_bound * (1 - z[key])
            )


# Kaynak: 05_inventory_simulation, hücre 449.
def classify_mip_expiry_groups(
    lots_df,
    planning_dates
):

    classified_lots_df = lots_df.copy()

    horizon_end = planning_dates.max()

    classified_lots_df["expiry_group"] = np.where(
        classified_lots_df["expiry_date"] < horizon_end,
        "Expiring",
        "Non-expiring"
    )

    return classified_lots_df


# Kaynak: 05_inventory_simulation, hücre 455.
def prepare_mip_inventory_pool(
    classified_lots_df,
    planning_dates
):

    expiring_lots_df = classified_lots_df.loc[
        classified_lots_df["expiry_group"] == "Expiring"
    ].copy()

    pool_lots_df = classified_lots_df.loc[
        classified_lots_df["expiry_group"] == "Non-expiring"
    ].copy()

    initial_quantity = int(
        pool_lots_df.loc[
            pool_lots_df["lot_type"] == "existing",
            "fixed_quantity"
        ].sum()
    )

    pending_arrivals = {
        date: 0
        for date in planning_dates
    }

    planned_arrivals = {
        date: []
        for date in planning_dates
    }

    for lot in pool_lots_df.itertuples(index=False):

        if lot.lot_type == "pending":

            if lot.arrival_date in pending_arrivals:

                pending_arrivals[lot.arrival_date] += (
                    int(lot.fixed_quantity)
                )

        elif lot.lot_type == "planned":

            if lot.arrival_date in planned_arrivals:

                planned_arrivals[lot.arrival_date].append(
                    lot.order_date
                )

    return {
        "expiring_lots_df": expiring_lots_df,
        "pool_lots_df": pool_lots_df,
        "initial_quantity": initial_quantity,
        "pending_arrivals": pending_arrivals,
        "planned_arrivals": planned_arrivals
    }


# Kaynak: 05_inventory_simulation, hücre 463.
def create_grouped_mip_variables(
    solver,
    pool,
    planning_dates,
    order_dates,
    active_expiring_lots,
    big_m
):

    variables = create_sparse_mip_variables(
        solver=solver,
        lots_df=pool["expiring_lots_df"],
        planning_dates=planning_dates,
        order_dates=order_dates,
        active_lots=active_expiring_lots,
        big_m=big_m
    )

    pool_I = {}
    pool_x = {}
    pool_z = {}

    for date in planning_dates:

        suffix = date.strftime("%Y%m%d")

        pool_I[date] = solver.NumVar(
            0,
            solver.infinity(),
            f"pool_I_{suffix}"
        )

        pool_x[date] = solver.NumVar(
            0,
            solver.infinity(),
            f"pool_x_{suffix}"
        )

        if active_expiring_lots[date]:

            pool_z[date] = solver.BoolVar(
                f"pool_z_{suffix}"
            )

    variables["pool_I"] = pool_I
    variables["pool_x"] = pool_x
    variables["pool_z"] = pool_z

    return variables


# Kaynak: 05_inventory_simulation, hücre 469.
def add_mip_pool_inventory_constraints(
    solver,
    variables,
    pool,
    planning_dates
):

    for day_index, date in enumerate(planning_dates):

        if day_index == 0:

            previous_inventory = pool["initial_quantity"]

        else:

            previous_inventory = variables["pool_I"][
                planning_dates[day_index - 1]
            ]

        pending_quantity = pool["pending_arrivals"][date]

        planned_quantity = solver.Sum([
            variables["q"][order_date]
            for order_date in pool["planned_arrivals"][date]
        ])

        solver.Add(
            variables["pool_I"][date]
            == previous_inventory
            + pending_quantity
            + planned_quantity
            - variables["pool_x"][date]
        )


# Kaynak: 05_inventory_simulation, hücre 470.
def add_grouped_mip_demand_constraints(
    solver,
    variables,
    planning_dates,
    active_expiring_lots,
    demand_lookup,
    min_stock_level
):

    for date in planning_dates:

        expiring_consumption = solver.Sum([
            variables["x"][(lot_id, date)]
            for lot_id in active_expiring_lots[date]
        ])

        expiring_inventory = solver.Sum([
            variables["I"][(lot_id, date)]
            for lot_id in active_expiring_lots[date]
        ])

        solver.Add(
            expiring_consumption
            + variables["pool_x"][date]
            + variables["u"][date]
            == demand_lookup[date]
        )

        solver.Add(
            expiring_inventory
            + variables["pool_I"][date]
            + variables["s"][date]
            >= min_stock_level
        )


# Kaynak: 05_inventory_simulation, hücre 471.
def add_mip_pool_fefo_constraints(
    solver,
    variables,
    planning_dates,
    active_expiring_lots,
    lot_upper_bounds,
    demand_lookup
):

    for date in planning_dates:

        active_lot_ids = active_expiring_lots[date]

        if not active_lot_ids:
            continue

        expiring_inventory = solver.Sum([
            variables["I"][(lot_id, date)]
            for lot_id in active_lot_ids
        ])

        expiring_upper_bound = sum(
            lot_upper_bounds[lot_id]
            for lot_id in active_lot_ids
        )

        solver.Add(
            variables["pool_x"][date]
            <= demand_lookup[date]
            * variables["pool_z"][date]
        )

        solver.Add(
            expiring_inventory
            <= expiring_upper_bound
            * (1 - variables["pool_z"][date])
        )


# Kaynak: 05_inventory_simulation, hücre 472.
def get_mip_pool_upper_bounds(
    pool,
    planning_dates,
    big_m
):

    pool_upper_bounds = {}

    cumulative_upper_bound = pool["initial_quantity"]

    for date in planning_dates:

        cumulative_upper_bound += (
            pool["pending_arrivals"][date]
        )

        cumulative_upper_bound += (
            len(pool["planned_arrivals"][date])
            * big_m
        )

        pool_upper_bounds[date] = (
            cumulative_upper_bound
        )

    return pool_upper_bounds


# Kaynak: 05_inventory_simulation, hücre 473.
def add_grouped_mip_stockout_constraints(
    solver,
    variables,
    pool,
    planning_dates,
    active_expiring_lots,
    lot_upper_bounds,
    demand_lookup,
    big_m
):

    pool_upper_bounds = get_mip_pool_upper_bounds(
        pool,
        planning_dates,
        big_m
    )

    for date in planning_dates:

        active_lot_ids = active_expiring_lots[date]

        expiring_inventory = solver.Sum([
            variables["I"][(lot_id, date)]
            for lot_id in active_lot_ids
        ])

        total_upper_bound = (
            pool_upper_bounds[date]
            + sum(
                lot_upper_bounds[lot_id]
                for lot_id in active_lot_ids
            )
        )

        solver.Add(
            variables["u"][date]
            <= demand_lookup[date]
            * variables["b"][date]
        )

        solver.Add(
            expiring_inventory
            + variables["pool_I"][date]
            <= total_upper_bound
            * (1 - variables["b"][date])
        )


# Kaynak: 05_inventory_simulation, hücre 474.
def add_all_grouped_mip_constraints(
    solver,
    variables,
    pool,
    planning_dates,
    order_dates,
    active_expiring_lots,
    demand_lookup,
    min_stock_level,
    big_m
):

    expiring_lots_df = pool["expiring_lots_df"]

    lot_upper_bounds = get_mip_lot_upper_bounds(
        expiring_lots_df,
        big_m
    )

    add_mip_order_constraints(
        solver,
        variables,
        order_dates,
        big_m
    )

    add_sparse_mip_inventory_constraints(
        solver,
        variables,
        expiring_lots_df,
        planning_dates
    )

    add_mip_pool_inventory_constraints(
        solver,
        variables,
        pool,
        planning_dates
    )

    add_grouped_mip_demand_constraints(
        solver,
        variables,
        planning_dates,
        active_expiring_lots,
        demand_lookup,
        min_stock_level
    )

    add_mip_fefo_constraints(
        solver,
        variables,
        planning_dates,
        active_expiring_lots,
        lot_upper_bounds,
        demand_lookup
    )

    add_mip_pool_fefo_constraints(
        solver,
        variables,
        planning_dates,
        active_expiring_lots,
        lot_upper_bounds,
        demand_lookup
    )

    add_grouped_mip_stockout_constraints(
        solver,
        variables,
        pool,
        planning_dates,
        active_expiring_lots,
        lot_upper_bounds,
        demand_lookup,
        big_m
    )


# Kaynak: 05_inventory_simulation, hücre 328.
def get_mip_cost_coefficients(
    parameters,
    penalty_multiplier
):

    assert penalty_multiplier > 0

    holding_cost = float(
        parameters["daily_holding_cost"]
    )

    return {
        "purchase_cost": float(
            parameters["unit_purchase_cost"]
        ),
        "fixed_order_cost": float(
            parameters["fixed_order_cost"]
        ),
        "holding_cost": holding_cost,
        "stockout_cost": float(
            parameters["stockout_penalty_cost"]
        ),
        "disposal_cost": float(
            parameters["disposal_cost"]
        ),
        "min_stock_shortfall_cost": (
            holding_cost * penalty_multiplier
        )
    }


# Kaynak: 05_inventory_simulation, hücre 479.
def set_grouped_mip_objective(
    solver,
    variables,
    costs
):

    cost_expressions = {

        "purchase_cost": solver.Sum([
            costs["purchase_cost"] * var
            for var in variables["q"].values()
        ]),

        "fixed_order_cost": solver.Sum([
            costs["fixed_order_cost"] * var
            for var in variables["y"].values()
        ]),

        "holding_cost": solver.Sum([
            costs["holding_cost"] * var
            for var in variables["I"].values()
        ]) + solver.Sum([
            costs["holding_cost"] * var
            for var in variables["pool_I"].values()
        ]),

        "stockout_cost": solver.Sum([
            costs["stockout_cost"] * var
            for var in variables["u"].values()
        ]),

        "disposal_cost": solver.Sum([
            costs["disposal_cost"] * var
            for var in variables["w"].values()
        ]),

        "min_stock_shortfall_cost": solver.Sum([
            costs["min_stock_shortfall_cost"] * var
            for var in variables["s"].values()
        ])
    }

    solver.Minimize(
        solver.Sum(list(cost_expressions.values()))
    )

    return cost_expressions


# Kaynak: 05_inventory_simulation, hücre 535.
def calculate_mip_optimality_gap(
    objective_value,
    best_bound
):

    assert np.isfinite(objective_value)
    assert np.isfinite(best_bound)

    absolute_gap = max(
        0.0,
        objective_value - best_bound
    )

    relative_gap = (
        absolute_gap
        / max(abs(objective_value), 1e-10)
    )

    return relative_gap * 100


# Kaynak: 05_inventory_simulation, hücre 537.
def solve_mip_with_time_limit(
    solver,
    time_limit_ms
):

    assert time_limit_ms > 0

    parameters_applied = (
        solver.SetSolverSpecificParametersAsString(
            "numerics/feastol = 1e-9"
        )
    )

    if not parameters_applied:
        raise RuntimeError(
            "SCIP numerical parameters could not be applied."
        )

    solver.SetTimeLimit(
        int(time_limit_ms)
    )

    start_time = time.perf_counter()

    status = solver.Solve()

    elapsed_time = (
        time.perf_counter() - start_time
    )

    status_name = mip_status_names.get(
        status,
        "UNKNOWN"
    )

    has_solution = status in (
        pywraplp.Solver.OPTIMAL,
        pywraplp.Solver.FEASIBLE
    )

    objective_value = None
    best_bound = None
    optimality_gap_pct = None

    if has_solution:

        solution_verified = solver.VerifySolution(
            1e-4,
            True
        )

        if not solution_verified:

            print("\nSolution verification failed.")

            for tolerance in [1e-6, 1e-5, 1e-4, 1e-3]:

                verified = solver.VerifySolution(
                    tolerance,
                    True
                )

                print(
                    f"Tolerance: {tolerance:.0e} | "
                    f"Verified: {verified}",
                    flush=True
                )

            has_solution = False

            status_name = "VERIFICATION_FAILED"

        else:

            objective_value = (
                solver.Objective().Value()
            )

            best_bound = (
                solver.Objective().BestBound()
            )

            optimality_gap_pct = (
                calculate_mip_optimality_gap(
                    objective_value,
                    best_bound
                )
            )

    return {
        "status": status,
        "status_name": status_name,
        "has_solution": has_solution,
        "objective_value": objective_value,
        "best_bound": best_bound,
        "optimality_gap_pct": optimality_gap_pct,
        "elapsed_time": elapsed_time,
        "time_limit_ms": time_limit_ms
    }


# Kaynak: 05_inventory_simulation, hücre 541.
def solve_limited_grouped_mip_plan(
    current_date,
    existing_lots_df,
    pending_orders_df,
    demand_df,
    parameters,
    penalty_multiplier,
    time_limit_ms=MIP_PRIMARY_TIME_LIMIT_MS
):

    current_date = pd.Timestamp(current_date)

    demand_df = (
        demand_df.sort_values("date")
        .reset_index(drop=True)
    )

    planning_dates = pd.DatetimeIndex(
        demand_df["date"]
    )

    nominal_lead_time = int(
        parameters["nominal_lead_time"]
    )

    shelf_life_days = int(
        parameters["shelf_life_days"]
    )

    min_stock_level = int(
        parameters["min_stock_level"]
    )

    assert len(planning_dates) > nominal_lead_time

    assert planning_dates.equals(
        pd.date_range(
            current_date + pd.Timedelta(days=1),
            periods=len(planning_dates),
            freq="D"
        )
    )

    assert np.isfinite(
        demand_df["predicted_demand"]
    ).all()

    assert (
        demand_df["predicted_demand"] >= 0
    ).all()

    order_schedule_df = prepare_mip_order_schedule(
        current_date,
        planning_dates,
        nominal_lead_time,
        shelf_life_days
    )

    order_dates = pd.DatetimeIndex(
        order_schedule_df["order_date"]
    )

    lots_df = prepare_mip_lots(
        existing_lots_df,
        pending_orders_df,
        order_schedule_df,
        shelf_life_days
    )

    classified_lots_df = classify_mip_expiry_groups(
        lots_df,
        planning_dates
    )

    pool = prepare_mip_inventory_pool(
        classified_lots_df,
        planning_dates
    )

    active_expiring_lots = get_mip_active_lots(
        pool["expiring_lots_df"],
        planning_dates
    )

    demand_lookup = (
        demand_df.set_index("date")
        ["predicted_demand"].to_dict()
    )

    big_m = calculate_mip_big_m(
        demand_df,
        min_stock_level
    )

    solver = pywraplp.Solver.CreateSolver("SCIP")

    assert solver is not None

    variables = create_grouped_mip_variables(
        solver,
        pool,
        planning_dates,
        order_dates,
        active_expiring_lots,
        big_m
    )

    add_all_grouped_mip_constraints(
        solver,
        variables,
        pool,
        planning_dates,
        order_dates,
        active_expiring_lots,
        demand_lookup,
        min_stock_level,
        big_m
    )

    costs = get_mip_cost_coefficients(
        parameters,
        penalty_multiplier
    )

    set_grouped_mip_objective(
        solver,
        variables,
        costs
    )

    solution = solve_mip_with_time_limit(
        solver,
        time_limit_ms
    )

    recommended_order_quantity = None

    if solution["has_solution"]:

        recommended_order_quantity = int(
            round(
                variables["q"][current_date]
                .solution_value()
            )
        )

    return {
        "solver": solver,
        "variables": variables,
        "lots_df": lots_df,
        "classified_lots_df": classified_lots_df,
        "pool": pool,
        "planning_dates": planning_dates,
        "order_dates": order_dates,
        "order_schedule_df": order_schedule_df,
        "active_expiring_lots": active_expiring_lots,
        "demand_lookup": demand_lookup,
        "costs": costs,
        "big_m": big_m,
        "recommended_order_quantity":
            recommended_order_quantity,
        **solution
    }


# Kaynak: 05_inventory_simulation, hücre 562.
def solve_robust_grouped_mip_plan(
    current_date,
    existing_lots_df,
    pending_orders_df,
    demand_df,
    parameters,
    penalty_multiplier,
    primary_time_limit_ms=MIP_PRIMARY_TIME_LIMIT_MS,
    retry_time_limit_ms=MIP_RETRY_TIME_LIMIT_MS
):

    solve_inputs = {
        "current_date": current_date,
        "existing_lots_df": existing_lots_df,
        "pending_orders_df": pending_orders_df,
        "demand_df": demand_df,
        "parameters": parameters,
        "penalty_multiplier": penalty_multiplier
    }

    first_result = solve_limited_grouped_mip_plan(
        **solve_inputs,
        time_limit_ms=primary_time_limit_ms
    )

    attempts = [first_result]

    if (
    not first_result["has_solution"]
    or first_result["status"] != pywraplp.Solver.OPTIMAL
):

        second_result = solve_limited_grouped_mip_plan(
            **solve_inputs,
            time_limit_ms=retry_time_limit_ms
        )

        attempts.append(second_result)

    valid_results = [
        result
        for result in attempts
        if result["has_solution"]
    ]

    if not valid_results:

        raise RuntimeError(
            f"No valid MIP solution. "
            f"Date: {current_date}, "
            f"Statuses: "
            f"{[r['status_name'] for r in attempts]}"
        )

    best_result = min(
        valid_results,
        key=lambda result: (
            result["objective_value"],
            result["status"] != pywraplp.Solver.OPTIMAL,
            result["optimality_gap_pct"]
        )
    ).copy()

    best_result["attempt_count"] = len(attempts)

    best_result["retry_used"] = len(attempts) > 1

    best_result["first_status"] = (
        first_result["status_name"]
    )

    best_result["attempt_statuses"] = [
        result["status_name"]
        for result in attempts
    ]

    best_result["total_solver_runtime"] = sum(
        result["elapsed_time"]
        for result in attempts
    )

    return best_result


# Kaynak: 05_inventory_simulation, hücre 340.
def extract_mip_order_results(result):

    order_results_df = (
        result["order_schedule_df"].copy()
    )

    variables = result["variables"]

    order_results_df["ordered_quantity"] = [
        int(round(
            variables["q"][date].solution_value()
        ))
        for date in result["order_dates"]
    ]

    order_results_df["order_decision"] = [
        int(round(
            variables["y"][date].solution_value()
        ))
        for date in result["order_dates"]
    ]

    return order_results_df


# Kaynak: 05_inventory_simulation, hücre 492.
def extract_grouped_mip_daily_results(result):

    variables = result["variables"]

    records = []

    for date in result["planning_dates"]:

        active_lot_ids = result[
            "active_expiring_lots"
        ][date]

        expiring_consumption = sum(
            variables["x"][(lot_id, date)].solution_value()
            for lot_id in active_lot_ids
        )

        expiring_inventory = sum(
            variables["I"][(lot_id, date)].solution_value()
            for lot_id in active_lot_ids
        )

        expired_quantity = sum(
            var.solution_value()
            for (lot_id, var_date), var
            in variables["w"].items()
            if var_date == date
        )

        pool_consumption = variables[
            "pool_x"
        ][date].solution_value()

        pool_inventory = variables[
            "pool_I"
        ][date].solution_value()

        records.append({
            "date": date,

            "fulfilled_demand":
                expiring_consumption + pool_consumption,

            "remaining_inventory":
                expiring_inventory + pool_inventory,

            "expired_quantity":
                expired_quantity,

            "predicted_demand":
                result["demand_lookup"][date],

            "unmet_demand":
                variables["u"][date].solution_value(),

            "min_stock_shortfall":
                variables["s"][date].solution_value()
        })

    return pd.DataFrame(records)


# Kaynak: 05_inventory_simulation, hücre 496.
def extract_grouped_mip_cost_results(result):

    order_df = extract_mip_order_results(result)

    daily_df = extract_grouped_mip_daily_results(
        result
    )

    costs = result["costs"]

    cost_values = {

        "purchase_cost":
            order_df["ordered_quantity"].sum()
            * costs["purchase_cost"],

        "fixed_order_cost":
            order_df["order_decision"].sum()
            * costs["fixed_order_cost"],

        "holding_cost":
            daily_df["remaining_inventory"].sum()
            * costs["holding_cost"],

        "stockout_cost":
            daily_df["unmet_demand"].sum()
            * costs["stockout_cost"],

        "disposal_cost":
            daily_df["expired_quantity"].sum()
            * costs["disposal_cost"],

        "min_stock_shortfall_cost":
            daily_df["min_stock_shortfall"].sum()
            * costs["min_stock_shortfall_cost"]
    }

    cost_values["total_cost"] = sum(
        cost_values.values()
    )

    return pd.DataFrame([
        {
            "cost_component": name,
            "cost": value
        }

        for name, value in cost_values.items()
    ])


# Kaynak: 05_inventory_simulation, hücre 639.
def create_weekly_mip_order_plan(
    scenario_id,
    replication_id,
    sku_id,
    current_date,
    inventory_df,
    pending_orders_df,
    model_name,
    penalty_multiplier,
    forecast_provider,
    parameter_lookup
):

    current_date = pd.Timestamp(current_date)

    parameters = parameter_lookup.loc[
        (scenario_id, sku_id)
    ]

    planning_days = get_weekly_mip_planning_days(
        scenario_id,
        sku_id,
        parameter_lookup
    )

    demand_df = forecast_provider(
        scenario_id,
        replication_id,
        model_name,
        sku_id,
        current_date,
        planning_days
    )

    existing_lots_df = prepare_mip_existing_lots(
        inventory_df,
        current_date
    )

    prepared_pending_df = prepare_mip_pending_orders(
        pending_orders_df,
        scenario_id,
        sku_id,
        current_date,
        parameter_lookup
    )

    result = solve_robust_grouped_mip_plan(
        current_date=current_date,
        existing_lots_df=existing_lots_df,
        pending_orders_df=prepared_pending_df,
        demand_df=demand_df,
        parameters=parameters,
        penalty_multiplier=penalty_multiplier
    )

    order_results_df = extract_mip_order_results(
        result
    )

    weekly_order_dates = pd.date_range(
        start=current_date,
        periods=MIP_REPLANNING_INTERVAL_DAYS,
        freq="D"
    )

    weekly_order_plan_df = (
        order_results_df.loc[
            order_results_df["order_date"].isin(
                weekly_order_dates
            )
        ]
        .copy()
        .reset_index(drop=True)
    )

    assert len(weekly_order_plan_df) == (
        MIP_REPLANNING_INTERVAL_DAYS
    )

    assert pd.DatetimeIndex(
        weekly_order_plan_df["order_date"]
    ).equals(weekly_order_dates)

    assert (
        weekly_order_plan_df["ordered_quantity"] >= 0
    ).all()

    return weekly_order_plan_df, result


# Kaynak: 05_inventory_simulation, hücre 640.
def create_weekly_mip_order_policy(
    model_name,
    penalty_multiplier,
    forecast_provider,
    parameter_lookup
):

    weekly_order_lookup = {}

    planning_records = []
    task_key = None

    def order_policy(
        scenario_id,
        replication_id,
        sku_id,
        current_date,
        inventory_df,
        pending_orders_df
    ):

        nonlocal task_key
        key = (scenario_id, replication_id, sku_id)
        if task_key is None:
            task_key = key
        elif task_key != key:
            raise ValueError("Create a separate policy for each simulation task.")

        current_date = pd.Timestamp(current_date)

        if current_date not in weekly_order_lookup:

            weekly_plan_df, result = (
                create_weekly_mip_order_plan(
                    scenario_id=scenario_id,
                    replication_id=replication_id,
                    sku_id=sku_id,
                    current_date=current_date,
                    inventory_df=inventory_df,
                    pending_orders_df=pending_orders_df,
                    model_name=model_name,
                    penalty_multiplier=penalty_multiplier,
                    forecast_provider=forecast_provider,
                    parameter_lookup=parameter_lookup
                )
            )

            weekly_order_lookup.clear()

            weekly_order_lookup.update(
                weekly_plan_df.set_index("order_date")
                ["ordered_quantity"].to_dict()
            )

            planning_records.append({
                "scenario_id": scenario_id,
                "replication_id": replication_id,
                "sku_id": sku_id,
                "model": model_name,
                "planning_date": current_date,
                "planning_days":
                    len(result["planning_dates"]),
                "status": result["status_name"],
                "objective_value":
                    result["objective_value"],
                "best_bound": result["best_bound"],
                "optimality_gap_pct":
                    result["optimality_gap_pct"],
                "attempt_count":
                    result["attempt_count"],
                "retry_used": result["retry_used"],
                "solver_runtime":
                    result["total_solver_runtime"],
                "planned_order_quantity":
                    weekly_plan_df[
                        "ordered_quantity"
                    ].sum()
            })

        return int(
            weekly_order_lookup[current_date]
        )

    return order_policy, planning_records


# Her analiz için ayrı tahmin sağlayıcısı oluşturur.
# Tahmin takvimi ve ufuk uzatma kuralı notebook ile aynıdır.
def create_live_forecast_provider(historical_df, scenario_demand_df, scenario_id, replication_id):
    source = get_forecast_source(scenario_id)
    if not scenario_demand_df["scenario_id"].eq(source).all():
        raise ValueError("Demand must belong to the forecast source scenario.")
    if not scenario_demand_df["replication_id"].eq(replication_id).all():
        raise ValueError("Demand must belong to the selected replication.")

    columns = ["sku_id", "date", "daily_demand"]
    demand_df = pd.concat(
        [historical_df[columns], scenario_demand_df[columns]],
        ignore_index=True
    )
    demand_df["date"] = pd.to_datetime(demand_df["date"])
    origins = pd.DatetimeIndex(generate_forecast_schedule()["origin_date"])
    cache = {}

    def forecast_provider(scenario, replication, model_name, sku_id, current_date, planning_days):
        if get_forecast_source(scenario) != source or replication != replication_id:
            raise ValueError("Forecast provider context mismatch.")
        if model_name != LIVE_FORECAST_MODEL:
            raise ValueError("Only ARIMA is supported for live forecasts.")
        current_date = pd.Timestamp(current_date)
        available_origins = origins[origins <= current_date]
        if len(available_origins) == 0:
            raise ValueError("No forecast origin available.")
        origin = available_origins.max()
        key = (sku_id, origin)
        if key not in cache:
            forecasts, _ = generate_sku_forecast(demand_df, sku_id, origin)
            cache[key] = forecasts.set_index("date")["predicted_demand"].sort_index()
        forecast_series = cache[key]
        available_forecast = forecast_series.loc[forecast_series.index > current_date]
        planning_values = extend_planning_forecast(available_forecast.to_numpy(), planning_days)
        planning_dates = pd.date_range(current_date + pd.Timedelta(days=1), periods=planning_days, freq="D")
        return pd.DataFrame({
            "date": planning_dates,
            "predicted_demand": planning_values,
            "origin_date": origin,
            "is_extended": planning_dates > forecast_series.index.max()
        })

    return forecast_provider

