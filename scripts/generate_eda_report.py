import logging

from power import config
from power.analysis.report import make_report
from power.storage import Storage

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    storage = Storage()
    for hub in config.HUBS.values():
        make_report(storage, hub)
