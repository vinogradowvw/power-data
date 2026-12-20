import matplotlib.pyplot as plt
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf

from power.analysis.dataset import TARGET, categories_in_order
from power.analysis.statistics import fill_short_gaps

PRICE = "Цена, $/МВтч"


def missing_values(missing):
    missing["всего, %"][::-1].plot.barh(title="Пропуски", xlabel="% строк")


def price_distribution(dataset):
    lowest, highest = dataset[TARGET].quantile([0.001, 0.995])
    dataset.hist(column=TARGET, by="hub", bins=50, range=(lowest, highest), layout=(1, 3), figsize=(12, 3), sharey=True)
    plt.suptitle("Распределение цены FMM")


def daily_price(dataset):
    daily = dataset.pivot_table(index=dataset["local"].dt.date, columns="hub", values=TARGET)
    _, (daily_ax, rolling_ax) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    daily.plot(ax=daily_ax, title="Средняя цена за сутки", ylabel=PRICE)
    daily.rolling(7).mean().plot(ax=rolling_ax, title="Скользящее среднее за 7 дней", ylabel=PRICE)


def price_by_hour(dataset):
    _, (median_ax, negative_ax) = plt.subplots(1, 2, figsize=(12, 4))
    dataset.pivot_table(index="hour", columns="hub", values=TARGET, aggfunc="median").plot(
        ax=median_ax, title="Медианная цена по часам", ylabel=PRICE
    )
    (100 * dataset.pivot_table(index="hour", columns="hub", values="flag_negative")).plot(
        ax=negative_ax, title="Доля отрицательных цен по часам", ylabel="%"
    )


def price_heatmap(dataset, hub):
    median_price = dataset[dataset["hub"] == hub].pivot_table(index="month", columns="hour", values=TARGET, aggfunc="median")
    plt.figure(figsize=(12, 4))
    plt.imshow(median_price, aspect="auto")
    plt.yticks(range(len(median_price)), median_price.index)
    plt.colorbar(label=PRICE)
    plt.title(f"Медианная цена {hub} по месяцам и часам")
    plt.xlabel("hour")
    plt.ylabel("month")


def price_by_categories(dataset, features):
    _, axes = plt.subplots(1, len(features), figsize=(4 * len(features), 4))
    for ax, feature in zip(axes, features):
        categories = categories_in_order(dataset[feature])
        ax.boxplot(
            [dataset.loc[dataset[feature] == category, TARGET].dropna() for category in categories],
            tick_labels=[str(category) for category in categories],
            showfliers=False,
        )
        ax.tick_params(axis="x", rotation=45)
        ax.set(title=feature, ylabel=PRICE)


def correlation_matrix(dataset, columns):
    correlations = dataset[columns].corr(method="spearman")
    plt.figure(figsize=(8, 7))
    plt.imshow(correlations, cmap="coolwarm", vmin=-1, vmax=1)
    plt.xticks(range(len(columns)), columns, rotation=90)
    plt.yticks(range(len(columns)), columns)
    plt.colorbar()
    plt.title("Корреляция Спирмена")


def price_against_load(dataset, step=2000):
    _, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
    for ax, load in zip(axes, ["net_load_fcst", "load_fcst"]):
        load_bin = dataset[load] // step * step
        dataset.pivot_table(index=load_bin, columns="hub", values=TARGET, aggfunc="median").plot(
            ax=ax, marker="o", title=f"Медианная цена и {load}", xlabel=f"{load}, МВт", ylabel=PRICE
        )


def autocorrelation(series, title, lags=72):
    values = fill_short_gaps(series)
    figure, (acf_ax, pacf_ax) = plt.subplots(1, 2, figsize=(12, 4))
    plot_acf(values, ax=acf_ax, lags=lags)
    plot_pacf(values, ax=pacf_ax, lags=lags)
    figure.suptitle(title)
