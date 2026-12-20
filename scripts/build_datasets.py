import logging

import pandas as pd

from power.processing.dataset import build_final_dataset, build_hourly_dataset
from power.storage import Storage
from power.utils import previous_local_day

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    storage = Storage()
    build_final_dataset(storage, last_day=previous_local_day(pd.Timestamp.now("UTC")))
    build_hourly_dataset(storage)
