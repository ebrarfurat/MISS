import numpy as np
import pandas as pd

from .config import (
    DATA_DIR,
    EXPERIMENT_CONFIG,
    SCENARIO_IDS,
    TRAIN_START,
    TEST_START,
    TEST_END,
    VALIDATION_END,
    TRAIN_VALIDATION_SEED,
    TEST_SEEDS
)


# Mevcut ürün parametrelerini okur.
def load_sku_parameters():
    return pd.read_csv(
        DATA_DIR / "raw" / "sku_parameters.csv"
    )


# Mevsimselliğe bağlı beklenen günlük talebi hesaplar.
def calculate_expected_demand(
    dates,
    mean_daily_demand,
    seasonality_amplitude
):
    dates = pd.DatetimeIndex(dates)

    day_of_year = dates.dayofyear.to_numpy()

    days_in_year = np.where(
        dates.is_leap_year,
        366,
        365
    )

    peak_day = 15

    seasonal_factor = (
        1 + seasonality_amplitude * np.cos(
            2 * np.pi *
            (day_of_year - peak_day) / days_in_year
        )
    )

    return mean_daily_demand * seasonal_factor


# Gamma-Poisson dağılımıyla günlük talep üretir.
def generate_gamma_poisson_demand(
    expected_demand,
    k,
    rng
):
    expected_demand = np.asarray(
        expected_demand,
        dtype=float
    )

    if k <= 0:
        raise ValueError("k pozitif olmalıdır.")

    if not np.isfinite(expected_demand).all():
        raise ValueError("Geçersiz beklenen talep.")

    if np.any(expected_demand <= 0):
        raise ValueError(
            "Beklenen talep pozitif olmalıdır."
        )

    lambda_values = rng.gamma(
        shape=k,
        scale=expected_demand / k
    )

    daily_demand = rng.poisson(
        lam=lambda_values
    )

    return daily_demand


# Verilen ürünler için günlük talep veri seti üretir.
def generate_demand_dataset(sku_df, dates, seed):

    rng = np.random.default_rng(seed)

    demand_records = []

    for sku in sku_df.itertuples(index=False):

        expected = calculate_expected_demand(
            dates,
            sku.mean_daily_demand,
            sku.seasonality_amplitude
        )

        demand = generate_gamma_poisson_demand(
            expected_demand=expected,
            k=sku.k,
            rng=rng
        )

        sku_demand_df = pd.DataFrame({
            "date": dates,
            "sku_id": sku.sku_id,
            "demand_profile": sku.demand_profile,
            "expected_demand": expected,
            "daily_demand": demand
        })

        demand_records.append(sku_demand_df)

    return pd.concat(
        demand_records,
        ignore_index=True
    )


# Eğitim ve doğrulama dönemine ait geçmiş talebi üretir.
def generate_historical_demand(sku_df):

    dates = pd.date_range(
        TRAIN_START,
        TEST_END,
        freq="D"
    )

    demand_df = generate_demand_dataset(
        sku_df,
        dates,
        TRAIN_VALIDATION_SEED
    )

    historical_df = demand_df.loc[
        demand_df["date"] <= pd.Timestamp(
            VALIDATION_END
        )
    ].copy()

    return historical_df.reset_index(drop=True)


# Seçilen deney tekrarına ait test talebini üretir.
def generate_test_demand(
    sku_df,
    replication_id
):
    if not 1 <= replication_id <= len(TEST_SEEDS):
        raise ValueError("Geçersiz deney tekrarı.")

    seed = TEST_SEEDS[replication_id - 1]

    dates = pd.date_range(
        TEST_START,
        TEST_END,
        freq="D"
    )

    demand_df = generate_demand_dataset(
        sku_df,
        dates,
        seed
    )

    demand_df["replication_id"] = replication_id
    demand_df["seed"] = seed

    return demand_df


# S2 senaryosunun talep artışı parametrelerini üretir.
def generate_surge_parameters(dates, seed):

    surge_rng = np.random.default_rng(
        np.random.SeedSequence([seed, 2])
    )

    min_duration, max_duration = (
        EXPERIMENT_CONFIG["surge_duration_range"]
    )

    min_multiplier, max_multiplier = (
        EXPERIMENT_CONFIG["surge_multiplier_range"]
    )

    duration = int(
        surge_rng.integers(
            min_duration,
            max_duration + 1
        )
    )

    multiplier = float(
        surge_rng.uniform(
            min_multiplier,
            max_multiplier
        )
    )

    start_index = int(
        surge_rng.integers(
            0,
            len(dates) - duration + 1
        )
    )

    return {
        "surge_start": dates[start_index],
        "surge_end": dates[
            start_index + duration - 1
        ],
        "surge_duration": duration,
        "surge_multiplier": multiplier
    }


# Seçilen senaryoya ait talep verisini oluşturur.
def generate_scenario_demand(
    sku_df,
    scenario_id,
    replication_id
):
    if scenario_id not in SCENARIO_IDS:
        raise ValueError("Geçersiz senaryo.")

    demand_df = generate_test_demand(
        sku_df,
        replication_id
    )

    demand_df["scenario_id"] = scenario_id

    if scenario_id == "S2":

        dates = pd.date_range(
            TEST_START,
            TEST_END,
            freq="D"
        )

        seed = TEST_SEEDS[replication_id - 1]

        surge = generate_surge_parameters(
            dates,
            seed
        )

        mask = demand_df["date"].between(
            surge["surge_start"],
            surge["surge_end"]
        )

        demand_df.loc[
            mask, "expected_demand"
        ] *= surge["surge_multiplier"]

        demand_df.loc[mask, "daily_demand"] = (
            np.rint(
                demand_df.loc[
                    mask, "daily_demand"
                ] * surge["surge_multiplier"]
            ).astype(int)
        )

    return demand_df


# Senaryoya göre ürün parametrelerini düzenler.
def generate_scenario_parameters(
    sku_df,
    scenario_id
):
    if scenario_id not in SCENARIO_IDS:
        raise ValueError("Geçersiz senaryo.")

    result = sku_df.copy()

    if scenario_id == "S3":

        result["nominal_lead_time"] *= 2

    elif scenario_id == "S4":

        result["shelf_life_days"] = (
            np.maximum(
                30,
                result["shelf_life_days"] // 2
            ).astype(int)
        )

    result["scenario_id"] = scenario_id

    return result


# Rastgele tedarik süresi değişimlerini üretir.
def generate_lead_time_offsets(
    sku_df,
    dates,
    seed
):
    lead_time_rng = np.random.default_rng(
        np.random.SeedSequence([seed, 3])
    )

    records = []

    for sku in sku_df.itertuples(index=False):

        offsets = lead_time_rng.choice(
            EXPERIMENT_CONFIG["lead_time_offsets"],
            size=len(dates),
            p=EXPERIMENT_CONFIG[
                "lead_time_probabilities"
            ]
        )

        records.append(
            pd.DataFrame({
                "sku_id": sku.sku_id,
                "order_date": dates,
                "lead_time_offset": offsets
            })
        )

    return pd.concat(
        records,
        ignore_index=True
    )


# Seçilen senaryo için gerçekleşen tedarik sürelerini üretir.
def generate_scenario_lead_times(
    sku_df,
    scenario_id,
    replication_id
):
    if not 1 <= replication_id <= len(TEST_SEEDS):
        raise ValueError("Geçersiz deney tekrarı.")

    seed = TEST_SEEDS[replication_id - 1]

    dates = pd.date_range(
        TEST_START,
        TEST_END,
        freq="D"
    )

    offsets = generate_lead_time_offsets(
        sku_df,
        dates,
        seed
    )

    offsets["replication_id"] = replication_id
    offsets["seed"] = seed

    parameters = generate_scenario_parameters(
        sku_df,
        scenario_id
    )

    result = offsets.merge(
        parameters[
            ["sku_id", "nominal_lead_time"]
        ],
        on="sku_id",
        how="left",
        validate="many_to_one"
    )

    result["scenario_id"] = scenario_id

    result["actual_lead_time"] = (
        np.maximum(
            1,
            result["nominal_lead_time"]
            + result["lead_time_offset"]
        ).astype(int)
    )

    return result