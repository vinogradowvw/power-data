import io
import logging
import re
import zipfile
from datetime import date

import pandas as pd

from power import config
from power.utils import HttpClient, local_midnight_in_utc

log = logging.getLogger(__name__)

URL = "https://oasis.caiso.com/oasisapi/SingleZip"
CLIENT = HttpClient()


class OasisError(RuntimeError):
    pass


def fetch(name, start_date: date, end_date: date):
    """Длинная таблица: ts (начало интервала, UTC), метки отчёта, value."""
    report = config.OASIS_REPORTS[name]
    log.info("OASIS %s %s...%s", name, start_date, end_date)
    params = {"resultformat": 6, **report["params"]}

    start_date_ts, end_date_ts = local_midnight_in_utc(start_date), local_midnight_in_utc(end_date)

    df = download_report(params, start_date_ts, end_date_ts)

    df = format_dataframe(report, df)
    return df


def download_report(params, start: pd.Timestamp, end: pd.Timestamp):
    period = {
        "startdatetime": f"{start:%Y%m%dT%H:%M}-0000",
        "enddatetime": f"{end:%Y%m%dT%H:%M}-0000"
    }
    resp = CLIENT.get(URL, {**params, **period}).content
    return read_zip(resp)


def read_zip(content):
    """Ошибки приходят с кодом HTTP 200: внутри ZIP лежит XML вместо CSV."""
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        file_names = archive.namelist()
        csv_names = [name for name in file_names if name.lower().endswith(".csv")]
        if not csv_names:
            raise_oasis_error(archive.read(file_names[0]).decode("utf-8", "replace"))
        dataframes = []
        for name in csv_names:
            file = archive.open(name)
            df = pd.read_csv(file)
            dataframes.append(df)

        return pd.concat(dataframes, ignore_index=True)


def raise_oasis_error(answer):
    match = re.search(r"ERR_CODE>\s*(\d+)", answer)
    code = match[1] if match else "?"
    raise OasisError(f"код {code}\n\n ответ: {answer}")


def format_dataframe(report, df):
    names = {"INTERVALSTARTTIME_GMT": "ts", **report["label_columns"], report["value_column"]: "value"}
    df = df[list(names)].rename(columns=names)
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    df["value"] = pd.to_numeric(df["value"])

    key = ["ts", *report["label_columns"].values()]

    duplicated = df.duplicated(key).sum()
    if duplicated:
        log.warning("%s: %d повторов ключа, оставляем последние", report["params"]["queryname"], duplicated)

    df = df.drop_duplicates(key, keep="last").sort_values(key, ignore_index=True)
    return df
