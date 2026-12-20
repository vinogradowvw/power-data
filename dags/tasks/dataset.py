from power.processing.dataset import build_final_dataset, build_hourly_dataset
from power.storage import Storage
from power.utils import previous_local_day


def build_dataset(logical_date):
    build_day = previous_local_day(logical_date)
    storage = Storage()
    build_final_dataset(storage, last_day=build_day)


def build_hourly():
    storage = Storage()
    build_hourly_dataset(storage)
