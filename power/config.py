import os

from dotenv import load_dotenv

load_dotenv()

LOCAL_TZ = "America/Los_Angeles"

# Начало периода в калифорнийских сутках.
START = "2025-01-01"

S3_ENDPOINT = os.getenv("S3_ENDPOINT", "http://127.0.0.1:9000")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY", "power")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY", "power-local-only")
S3_BUCKET = os.getenv("S3_BUCKET", "power-data")

HUBS = {
    "TH_NP15_GEN-APND": "NP15",
    "TH_SP15_GEN-APND": "SP15",
    "TH_ZP26_GEN-APND": "ZP26",
}

# Отчёты CAISO OASIS. params уходят в запрос как есть, value_column - колонка с числом,
# label_columns - какие колонки отчёта оставить и как их назвать у нас.
OASIS_REPORTS = {
    "price_dam": {
        "params": {
            "queryname": "PRC_LMP",
            "version": 12,
            "market_run_id": "DAM",
            "node": ",".join(HUBS),
        },
        "value_column": "MW",
        "label_columns": {"NODE": "node", "LMP_TYPE": "component"},
    },
    "price_fmm": {
        "params": {
            "queryname": "PRC_RTPD_LMP",
            "version": 3,
            "market_run_id": "RTPD",
            "node": ",".join(HUBS),
        },
        "value_column": "PRC",
        "label_columns": {"NODE": "node", "LMP_TYPE": "component"},
    },
    "load_dam": {
        "params": {
            "queryname": "SLD_FCST",
            "version": 1,
            "market_run_id": "DAM",
            "tac_area_name": "CA ISO-TAC",
        },
        "value_column": "MW",
        "label_columns": {},
    },
    "ren_dam": {
        "params": {
            "queryname": "SLD_REN_FCST",
            "version": 1,
            "market_run_id": "DAM",
        },
        "value_column": "MW",
        "label_columns": {"TRADING_HUB": "hub", "RENEWABLE_TYPE": "kind"},
    },
    "gas": {
        "params": {
            "queryname": "PRC_FUEL",
            "version": 1,
            "fuel_region_id": "ALL",
        },
        "value_column": "PRC",
        "label_columns": {"FUEL_REGION_ID": "region"},
    },
    "ghg": {
        "params": {
            "queryname": "PRC_GHG_ALLOWANCE",
            "version": 1,
        },
        "value_column": "GHG_PRC_IDX",
        "label_columns": {},
    },
}


# Погода берётся в одной точке: Лос-Анджелес, там основная часть потребления CAISO.
WEATHER_LATITUDE = 34.05
WEATHER_LONGITUDE = -118.24
