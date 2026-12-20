import pandas as pd

from power.analysis.dataset import (
    TARGET,
    categories_in_order,
    columns_by_group,
)
from power.processing.features import SPIKE_PRICE

LONGEST_LAG = pd.Timedelta(days=2)


def overview(dataset):
    return pd.DataFrame([
        {
            "группа": group,
            "колонок": len(columns),
            "пропусков, %": 100 * dataset[columns].isna().mean().mean(),
        }
        for group, columns in columns_by_group(dataset).items()
    ]).set_index("группа")


def missing_values(dataset, top=15):
    """Второй столбец не считает начало периода, где лагам ещё неоткуда взяться."""
    after_warmup = dataset[dataset["ts"] >= dataset["ts"].min() + LONGEST_LAG]
    df = pd.DataFrame({
        "всего, %": 100 * dataset.isna().mean(),
        "без первых 2 дней, %": 100 * after_warmup.isna().mean(),
    })
    has_missing = df["всего, %"] > 0
    return df[has_missing].sort_values("всего, %", ascending=False).head(top)


def price_outliers(dataset):
    return pd.DataFrame({
        hub: describe_price(price.dropna()) for hub, price in dataset.groupby("hub")[TARGET]
    })


def describe_price(price):
    lower_quartile, upper_quartile = price.quantile([0.25, 0.75])
    whisker = 1.5 * (upper_quartile - lower_quartile)
    is_usual = price.between(lower_quartile - whisker, upper_quartile + whisker)
    return pd.Series({
        "среднее": price.mean(),
        "медиана": price.median(),
        "ст. откл.": price.std(),
        "асимметрия": price.skew(),
        "эксцесс": price.kurt(),
        "мин": price.min(),
        "макс": price.max(),
        "вне 1.5 IQR, %": 100 * (~is_usual).mean(),
        "отрицательных, %": 100 * (price < 0).mean(),
        f"выше {SPIKE_PRICE} $, %": 100 * (price > SPIKE_PRICE).mean(),
    })


def price_by_category(dataset, feature):
    by_category = dataset.groupby(feature)
    df = by_category[TARGET].agg(["count", "mean", "median", "std"])
    df["отрицательных, %"] = 100 * by_category["flag_negative"].mean()
    return df.reindex(categories_in_order(dataset[feature]))


def correlations_with_price(dataset, features):
    """Спирмен отдельно по хабам, чтобы не смешивать их уровни цен."""
    return pd.DataFrame({
        hub: rows[features].corrwith(rows[TARGET], method="spearman") for hub, rows in dataset.groupby("hub")
    })
