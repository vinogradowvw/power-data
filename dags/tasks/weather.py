from datetime import timedelta

from power.collection import weather
from power.collection.common import save_day
from power.storage import Storage
from power.utils import day_bounds, previous_local_day


def collect_day(logical_date):
    day = previous_local_day(logical_date)
    df = weather.fetch(day, day + timedelta(days=1))
    # Open-Meteo отдаёт две даты по UTC: оставляем только калифорнийские сутки
    start, end = day_bounds(day)
    df = df[(df["ts"] >= start) & (df["ts"] < end)].reset_index(drop=True)
    save_day(Storage(), "weather_forecast", day, df)
