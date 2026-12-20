import logging
from datetime import date, timedelta

import pandas as pd

from power import config
from power.processing import dataframes, features
from power.processing.checks import check_final_table
from power.storage import final_dataset_key, hourly_dataset_key
from power.utils import ffill_quarters, quarter_hour_grid

log = logging.getLogger(__name__)


def build_final_dataset(storage, last_day: date):
    end_day = f"{last_day + timedelta(days=1):%Y-%m-%d}"
    grid = quarter_hour_grid(config.START, end_day)
    log.info("сетка: %d интервалов, %s ... %s", len(grid), grid[0], grid[-1])

    shared = shared_features(storage, grid)

    price_dam = storage.read_raw("price_dam")
    dam = ffill_quarters(
        dataframes.hub_prices(price_dam, "LMP"),
        grid
    )
    dam_mcc = ffill_quarters(
        dataframes.hub_prices(price_dam, "MCC"),
        grid
    )
    fmm = dataframes.hub_prices(storage.read_raw("price_fmm"), "LMP").reindex(grid)

    for hub in config.HUBS.values():
        log.info("хаб %s", hub)
        # цены в одном хабе
        hub_df = features.hub_features(dam[hub], dam_mcc[hub], fmm[hub])
        # джойним к общим данным
        dataset = shared.join(hub_df).rename_axis("ts").reset_index()

        check_final_table(dataset, expected_rows=len(grid))
        storage.write_dataframe(final_dataset_key(hub), dataset, {"hub": hub, "start": config.START, "end": end_day})


def shared_features(storage, grid):
    """Признаки, общие для всех хабов: из raw на 15-минутную сетку grid. Натуральный ключ - ts."""
    load = ffill_quarters(
        dataframes.system_load(storage.read_raw("load_dam")),
        grid
    )
    renewables = ffill_quarters(
        dataframes.total_renewables(storage.read_raw("ren_dam")),
        grid
    )
    weather = ffill_quarters(
        dataframes.hourly_weather(storage.read_raw("weather_forecast")),
        grid
    )
    gas = ffill_quarters(
        dataframes.median_gas_price(storage.read_raw("gas")),
        grid
    )
    # цена квот суточная, а осенью бывают сутки из 25 часов (смена времени на зимнее)
    carbon = ffill_quarters(
        dataframes.carbon_price(storage.read_raw("ghg")),
        grid,
        fill_limit="25h"
    )
    return pd.concat(
        [
            features.calendar_features(grid),
            features.load_forecast_features(load, renewables),
            features.weather_forecast_features(weather),
            features.fuel_features(gas, carbon),
        ], axis=1
    )


def build_hourly_dataset(storage):

    hourly_target = "target_fmm_hour"
    quarters_per_hour = 4

    for hub in config.HUBS.values():
        dataset = storage.read_dataframe(final_dataset_key(hub))

        rows = dataset.set_index("ts")
        hours = rows.resample("1h")
        feature_columns = [column for column in rows if not features.is_outcome(column)]

        # дробные числа усредняем за час, остальное (календарь, группы) берём из первого интервала.
        numbers = [column for column in feature_columns if pd.api.types.is_float_dtype(rows[column])]
        categories = [column for column in feature_columns if column not in numbers]

        df = (
            hours[numbers].mean()
            .join(
                hours[categories].first()
            )
        )

        # тут считаем, где есть все 4 интервала в часе, чтобы правильно посчитать среднее таргета
        has_all_quarters = hours["target_fmm"].count() == quarters_per_hour
        df[hourly_target] = hours["target_fmm"].mean().where(has_all_quarters)
        df = df.drop(columns="quarter").reset_index()

        check_final_table(df, expected_rows=len(dataset) // 4, targets=[hourly_target])
        key = hourly_dataset_key(hub)
        storage.write_dataframe(key, df, {"hub": hub, "source": final_dataset_key(hub)})
