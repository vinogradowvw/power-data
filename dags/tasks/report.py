from power import config
from power.analysis.report import make_report
from power.storage import Storage

HUBS = list(config.HUBS.values())


def report_for_hub(hub):
    make_report(Storage(), hub)
