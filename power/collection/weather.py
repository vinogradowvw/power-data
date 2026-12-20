import logging
from datetime import date

import pandas as pd

from power import config
from power.utils import HttpClient

log = logging.getLogger(__name__)

URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
CLIENT = HttpClient()
RENAMING = {
    "temperature_2m_previous_day1": "temperature",
    "shortwave_radiation_previous_day1": "radiation",
    "wind_speed_80m_previous_day1": "wind",
}


def fetch(start_date: date, end_day: date):
    """Почасовой прогноз в Лос-Анджелесе: колонки ts (UTC), temperature, radiation, wind."""
    log.info("Open-Meteo %s...%s", start_date, end_day)
    answer = CLIENT.get(URL, {
        "latitude": config.WEATHER_LATITUDE,
        "longitude": config.WEATHER_LONGITUDE,
        "hourly": ",".join(RENAMING),
        "timezone": "GMT",
        "start_date": f"{start_date:%Y-%m-%d}",
        # Калифорнийские сутки кончаются уже на следующий день по UTC.
        "end_date": f"{end_day:%Y-%m-%d}",
    }).json()
    df = pd.DataFrame(answer["hourly"]).rename(columns={"time": "ts", **RENAMING})
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    return df
