import holidays
import numpy as np
import pandas as pd

from power import config

SPIKE_PRICE = 200  # $/МВтч
OUTCOME_PREFIXES = ("target_", "flag_")  # то что известно только в момент поставки (в модель как признак нельзя подавать)


def is_outcome(column):
    return column.startswith(OUTCOME_PREFIXES)


def value_before(values, lag):
    """Значение за lag до этого же интервала."""
    return values.reindex(values.index - pd.Timedelta(lag)).set_axis(values.index)


def value_before_delivery_hour(values, lag):
    """Значение за lag до начала часа: одинаково для всех четырёх интервалов часа."""
    return values.reindex(values.index.floor("h") - pd.Timedelta(lag)).set_axis(values.index)


def calendar_features(grid: pd.DatetimeIndex):
    local = grid.tz_convert(config.LOCAL_TZ)
    california_holidays = holidays.US(subdiv="CA", years=local.year.unique().tolist())
    return pd.DataFrame({
        "hour": local.hour,
        "quarter": local.minute // 15,
        "weekday": local.day_of_week,
        "month": local.month,
        "is_weekend": local.day_of_week >= 5,
        "is_holiday": [day in california_holidays for day in local.date],
    }, index=grid)


def load_forecast_features(load, renewables):
    """load - ряд по ts, МВт; renewables - ts x [solar, wind], МВт."""
    total_renewables = renewables["solar"] + renewables["wind"]
    net_load = load - total_renewables
    ramp_3h = net_load - value_before(net_load, "3h")
    return pd.DataFrame({
        "load_fcst": load,
        "solar_fcst": renewables["solar"],
        "wind_fcst": renewables["wind"],
        "net_load_fcst": net_load,
        "net_load_ramp_1h": net_load - value_before(net_load, "1h"),
        "net_load_ramp_3h": ramp_3h,
        "renewable_share_fcst": total_renewables / load,
        # группами по 5 ГВт
        "net_load_bucket": pd.cut(
            net_load,
            [-np.inf, 5_000, 10_000, 15_000, 20_000, 25_000, 30_000, np.inf],
            labels=["<5 ГВт", "5-10 ГВт", "10-15 ГВт", "15-20 ГВт", "20-25 ГВт", "25-30 ГВт", ">30 ГВт"],
        ),
        # больше 3 ГВт за 3 часа в любую сторону - быстрый рост или спад
        "ramp_regime": pd.cut(ramp_3h, [-np.inf, -3_000, 3_000, np.inf], labels=["falling", "flat", "rising"]),
    })


def weather_forecast_features(weather):
    """weather - ts x [temp, radiation, wind_speed], прогноз в Лос-Анджелесе."""
    comfortable_temperature = 18
    return weather.add_suffix("_fcst").assign(
        cooling_degrees=(weather["temp"] - comfortable_temperature).clip(lower=0),
        heating_degrees=(comfortable_temperature - weather["temp"]).clip(lower=0),
    )


def fuel_features(gas, carbon):
    """gas - ряд по ts, $/MMBtu; carbon - ряд по ts, $/т CO2. Берём вчерашние значения: сегодняшние ещё не опубликованы."""
    gas_per_mwh = 7.5  # MMBtu газа на МВтч
    carbon_per_mmbtu = 0.053  # т CO2 на MMBtu
    gas, carbon = value_before(gas, "1D"), value_before(carbon, "1D")
    return pd.DataFrame({
        "gas_lag_24h": gas,
        "ghg_lag_24h": carbon,
        "gas_unit_cost": gas_per_mwh * (gas + carbon_per_mmbtu * carbon),
    })


def hub_features(dam, dam_mcc, fmm):
    """Цены одного хаба: признаки, таргет и флаги.
    dam, dam_mcc, fmm - ряды по ts: LMP DAM, компонент перегрузки DAM и LMP FMM, $/МВтч.
    """
    def last_known(values):
        # последний интервал FMM, закончившийся к моменту решения: [H-90, H-75)
        return value_before_delivery_hour(values, "90min")

    gap = fmm - dam
    gap_over_day = gap.rolling(96, min_periods=90)
    return pd.DataFrame({
        "dam_lmp": dam,
        # дешевле системной цены, без перегрузки или дороже
        "dam_congestion": pd.cut(dam_mcc, [-np.inf, -1, 1, np.inf], labels=["cheaper", "none", "dearer"]),
        "fmm_last": last_known(fmm),
        "gap_last": last_known(gap),
        "gap_mean_24h": last_known(gap_over_day.mean()),
        "gap_std_24h": last_known(gap_over_day.std()),
        # скачки и отрицательные цены
        "target_fmm": fmm,
        "flag_negative": fmm < 0,
        "flag_spike": fmm > SPIKE_PRICE,
    })
