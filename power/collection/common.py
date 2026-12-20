import hashlib
import logging
from datetime import date

import pandas as pd

from power.utils import day_bounds

log = logging.getLogger(__name__)


def save_day(
    storage,
    dataset,
    day: date,
    df
):
    if df.empty:
        raise RuntimeError(f"{dataset} за {day}: источник не вернул данных")
    key = raw_key(dataset, day)
    hash = content_hash(df)
    saved = storage.read_metadata(key)
    if saved and saved.get("hash") == hash:
        log.info("пропуск %s: такие данные уже сохранены", key)
        return
    start, end = day_bounds(day)
    storage.write_dataframe(key, df, {
        "period_start": start.isoformat(),
        "period_end": end.isoformat(),
        "hash": hash,
        "rows": str(len(df)),
    })


def raw_key(dataset, day: date):
    return f"raw/{dataset}/{day:%Y-%m-%d}.parquet"


def content_hash(df):
    """Хэш строк"""
    ordered = df.sort_values(list(df.columns), ignore_index=True)
    row_hashes = pd.util.hash_pandas_object(ordered, index=False)
    return hashlib.sha256(row_hashes.to_numpy().tobytes()).hexdigest()
