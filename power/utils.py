import logging
import time
from datetime import timedelta

import pandas as pd
import requests

from power import config

log = logging.getLogger(__name__)


class HttpClient:
    NO_RETRY_ON_ERRORS = {429, 500, 502, 503, 504}

    def __init__(self, timeout=180, max_attempts=6):
        self.wait_between_req = 5
        self.timeout = timeout
        self.max_attempts = max_attempts
        self.last_request_at = 0.0

    def get(self, url, params=None):
        for attempt in range(1, self.max_attempts + 1):
            self.__attemp_wait()
            try:
                response = requests.get(url, params=params, timeout=self.timeout)
            except (requests.ConnectionError, requests.Timeout) as error:
                problem = repr(error)
            else:
                if response.ok:
                    return response
                self.__on_error(response)
                problem = f"HTTP {response.status_code}"
            finally:
                self.last_request_at = time.monotonic()

            if attempt < self.max_attempts:
                delay = 15
                log.warning("%s, попытка %d, повтор через %d с", problem, attempt, delay)
                time.sleep(delay)

        raise RuntimeError(f"{url}: не удалось после {self.max_attempts} попыток ({problem})")

    def __attemp_wait(self):
        next_request_at = self.last_request_at + self.wait_between_req
        time.sleep(max(0.0, next_request_at - time.monotonic()))

    def __on_error(self, response):
        if response.status_code not in self.NO_RETRY_ON_ERRORS:
            raise RuntimeError(f"HTTP {response.status_code}: {response.text[:300]}")


# Время
def previous_local_day(moment):
    """Последние калифорнийские сутки, которые целиком закончились к моменту moment."""
    return pd.Timestamp(moment).tz_convert(config.LOCAL_TZ).date() - timedelta(days=1)


def local_midnight_in_utc(day) -> pd.Timestamp:
    """приведение к часовому поясу"""
    return pd.Timestamp(day).tz_localize(config.LOCAL_TZ).tz_convert("UTC")


def day_bounds(day):
    """Границы дня в формате timestamp"""
    return local_midnight_in_utc(day), local_midnight_in_utc(day + timedelta(days=1))


# 15-минутная сетка
def quarter_hour_grid(start_date: str, end_day: str) -> pd.DatetimeIndex:
    """Все 15-минутные интервалы калифорнийских суток от start_date включительно до end_day не включительно."""
    return pd.date_range(
        local_midnight_in_utc(start_date),
        local_midnight_in_utc(end_day),
        freq=pd.Timedelta(minutes=15),
        inclusive="left",
        name="ts",
    )


def ffill_quarters(df, grid: pd.DatetimeIndex, fill_limit="1h"):
    """
    Повторяет значения, которые имеют меньшую периодичность
    на все 15-минутные интервалы, но не заполняет настоящие пропуски.
    """
    repeats = int(pd.Timedelta(fill_limit) / pd.Timedelta(minutes=15)) - 1
    all_times = grid.union(df.index)
    return df.reindex(all_times).ffill(limit=repeats).reindex(grid)

