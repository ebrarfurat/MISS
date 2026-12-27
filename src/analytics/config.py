import json
from pathlib import Path


# Proje dizinleri
PROJECT_ROOT = Path(__file__).resolve().parents[2]

CONFIG_DIR = PROJECT_ROOT / "configs"
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"


# JSON yapılandırma dosyalarını okur.
def load_json(file_path: Path) -> dict:
    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


# Mevcut deney yapılandırmaları
EXPERIMENT_CONFIG = load_json(
    CONFIG_DIR / "experiment_config.json"
)

FORECAST_CONFIG = load_json(
    CONFIG_DIR / "selected_forecast_models.json"
)


# Deney parametreleri
FORECAST_HORIZON = EXPERIMENT_CONFIG["forecast_horizon"]
SCENARIO_IDS = tuple(EXPERIMENT_CONFIG["scenario_ids"])

SKU_SEED = EXPERIMENT_CONFIG["sku_seed"]
TRAIN_VALIDATION_SEED = EXPERIMENT_CONFIG["train_validation_seed"]

TEST_SEEDS = tuple(EXPERIMENT_CONFIG["test_seeds"])
REPLICATION_COUNT = len(TEST_SEEDS)


# Deney dönemleri
TRAIN_START = EXPERIMENT_CONFIG["train_start"]
TRAIN_END = EXPERIMENT_CONFIG["train_end"]

VALIDATION_START = EXPERIMENT_CONFIG["validation_start"]
VALIDATION_END = EXPERIMENT_CONFIG["validation_end"]

TEST_START = EXPERIMENT_CONFIG["test_start"]
TEST_END = EXPERIMENT_CONFIG["test_end"]


# Araştırmada değerlendirilen modeller
RESEARCH_MODELS = tuple(FORECAST_CONFIG["active_models"])


# Karar destek sisteminde kullanılacak canlı tahmin modeli
LIVE_FORECAST_MODEL = "ARIMA"

ARIMA_ORDER = tuple(FORECAST_CONFIG["ARIMA"]["order"])


# Yapılandırma tutarlılığı
if FORECAST_HORIZON != FORECAST_CONFIG["forecast_horizon"]:
    raise ValueError("Forecast horizon mismatch.")

if LIVE_FORECAST_MODEL not in RESEARCH_MODELS:
    raise ValueError("Live forecast model is not active.")