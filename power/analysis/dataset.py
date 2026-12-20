import pandas as pd

from power import config
from power.processing.features import is_outcome
from power.storage import Storage, final_dataset_key, hourly_dataset_key

TARGET = "target_fmm"


def load_dataset(bucket=None):
    """15-минутные таблицы всех хабов одна под другой, с колонкой hub: для сравнения хабов в обзоре."""
    storage = Storage(bucket or config.S3_BUCKET)
    dataset = pd.concat(
        [storage.read_dataframe(final_dataset_key(hub)).assign(hub=hub) for hub in config.HUBS.values()],
        ignore_index=True,
    )
    return dataset.assign(local=dataset["ts"].dt.tz_convert(config.LOCAL_TZ))


def load_hourly_series(hub, bucket=None):
    """Часовой ряд одного хаба: на нём строится SARIMAX."""
    return Storage(bucket or config.S3_BUCKET).read_dataframe(hourly_dataset_key(hub)).set_index("ts")


def columns_by_group(dataset):
    columns = [column for column in dataset if column not in ("ts", "local")]
    features = [column for column in columns if not is_outcome(column)]
    numbers = [column for column in features if pd.api.types.is_float_dtype(dataset[column])]
    return {
        "признаки: числовые": numbers,
        "признаки: категориальные": [column for column in features if column not in numbers],
        "таргеты": [column for column in columns if column.startswith("target_")],
        "пометки": [column for column in columns if column.startswith("flag_")],
    }


def categories_in_order(values):
    """Категории, которые есть в данных: у групп в их естественном порядке, у остальных по возрастанию."""
    present = set(values.dropna().unique())
    if isinstance(values.dtype, pd.CategoricalDtype):
        return [category for category in values.cat.categories if category in present]
    return sorted(present)
