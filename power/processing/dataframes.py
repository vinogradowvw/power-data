import pandas as pd

from power import config


def hub_prices(prices, component):
    """Один компонент цены по хабам.

    prices - как в raw/price_*: колонки ts, node (TH_NP15_GEN-APND, ...), component (LMP, MCE, MCC, MCL, MGHG), value.
    Возвращает ts x [NP15, SP15, ZP26].
    """
    rows = prices[prices["component"] == component]
    return rows.assign(hub=rows["node"].map(config.HUBS)).pivot(index="ts", columns="hub", values="value")


def system_load(load):
    """load - как в raw/load_dam: колонки ts, value (МВт, вся CAISO). Возвращает ряд по ts."""
    return load.set_index("ts")["value"]


def total_renewables(renewables):
    """Прогноз солнца и ветра, сумма по трём хабам.

    renewables - как в raw/ren_dam: колонки ts, hub (NP15, SP15, ZP26, ...), kind (Solar, Wind), value (МВт).
    Возвращает ts x [solar, wind]; если нет хотя бы одного хаба, сумма пустая.
    """
    rows = renewables[renewables["hub"].isin(config.HUBS.values())]
    by_kind_and_hub = rows.assign(kind=rows["kind"].str.lower()).pivot(index="ts", columns=["kind", "hub"], values="value")
    return pd.DataFrame({kind: by_kind_and_hub[kind].sum(axis=1, skipna=False) for kind in ("solar", "wind")})


def hourly_weather(weather):
    """weather - как в raw/weather_forecast: колонки ts, temperature (градусы C), radiation (Вт/м2), wind (м/с на 80 м).

    Возвращает ts x [temp, radiation, wind_speed].
    """
    return weather.set_index("ts").rename(columns={"temperature": "temp", "wind": "wind_speed"})


def median_gas_price(gas):
    """Медиана по калифорнийским регионам без надбавки за квоты (без GHG), которые есть весь период.

    gas - как в raw/gas: колонки ts, region (FRPGE..., FRSCE..., ...), value ($/MMBtu). Возвращает ряд по ts.
    """
    gas = gas[gas["region"].str.match(r"FR(PGE|SCE|SDG)") & ~gas["region"].str.endswith("GHG")]
    by_region = gas.pivot(index="ts", columns="region", values="value")
    always_present = by_region.columns[by_region.notna().mean() > 0.99]
    return by_region[always_present].median(axis=1)


def carbon_price(allowances):
    """allowances - как в raw/ghg: колонки ts, value ($/т CO2, раз в сутки). Возвращает ряд по ts."""
    return allowances.set_index("ts")["value"]
