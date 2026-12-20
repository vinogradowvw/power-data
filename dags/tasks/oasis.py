from datetime import timedelta

from power import config
from power.collection import oasis
from power.collection.common import save_day
from power.storage import Storage
from power.utils import previous_local_day

REPORTS = list(config.OASIS_REPORTS)


def collect_day(report, logical_date):
    day = previous_local_day(logical_date)
    df = oasis.fetch(report, day, day + timedelta(days=1))
    storage = Storage()
    save_day(storage, report, day, df)
