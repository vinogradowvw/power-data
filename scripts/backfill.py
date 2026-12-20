import logging
import sys
from datetime import date, timedelta

from power import config
from power.collection import oasis, weather
from power.collection.common import save_day
from power.storage import Storage
from power.utils import day_bounds

log = logging.getLogger(__name__)

DAYS_PER_REQUEST = 30  # oasis отдаёт не больше 31 дня за запрос


def save_by_days(storage, dataset, df, start, end):
    """ чтобы хранить так как это выглядело бы если бы запускали airflow backfill
    """
    day = start
    while day < end:
        day_start, day_end = day_bounds(day)
        day_df = df[(df["ts"] >= day_start) & (df["ts"] < day_end)].reset_index(drop=True)
        if day_df.empty:
            log.warning("%s за %s: источник не вернул данных", dataset, day)
        else:
            save_day(storage, dataset, day, day_df)
        day += timedelta(days=1)


def backfill_report(storage, report, start, end):
    """Если в периоде нет хотя бы одного часа, OASIS отвечает ошибкой на весь период: тогда берём его по дням.
    """
    try:
        fetched = oasis.fetch(report, start, end)
        save_by_days(storage, report, fetched, start, end)
    except oasis.OasisError:
        log.warning("%s %s...%s: ошибка на весь период, запрашиваем по дням", report, start, end)
        day = start
        while day < end:
            next_day = day + timedelta(days=1)
            try:
                fetched = oasis.fetch(report, day, next_day)
                save_by_days(storage, report, fetched, day, next_day)
            except oasis.OasisError as error:
                log.warning("%s за %s не загружен: %s", report, day, error)
            day = next_day


def backfill(first_day, last_day):
    storage = Storage()
    start = first_day
    while start <= last_day:
        end = min(start + timedelta(days=DAYS_PER_REQUEST), last_day + timedelta(days=1))
        for report in config.OASIS_REPORTS:
            backfill_report(storage, report, start, end)
        save_by_days(storage, "weather_forecast", weather.fetch(start, end), start, end)
        start = end


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    backfill(date.fromisoformat(sys.argv[1]), date.fromisoformat(sys.argv[2]))
