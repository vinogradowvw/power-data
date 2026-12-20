import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller, kpss


def stationarity_tests(price):
    """ADF: малое p = единичного корня нет. KPSS: малое p = ряд не стационарен."""
    variants = {
        "цена": price,
        "разность за час": price.diff(),
        "разность за сутки": price.diff(24),
    }
    rows = []
    for name, series in variants.items():
        series = fill_short_gaps(series)
        rows.append({"ряд": name, "ADF p": adfuller(series)[1], "KPSS p": kpss(series, nlags="auto")[1]})
    return pd.DataFrame(rows).set_index("ряд")


def fill_short_gaps(series):
    return series.interpolate(limit=3).dropna()


def regress_price(hourly, factors):
    """Обычная линейная регрессия."""
    known = hourly[["target_fmm_hour", *factors]].dropna()
    return sm.OLS(known["target_fmm_hour"], sm.add_constant(known[factors])).fit()


def factor_effects(regression):
    interval = regression.conf_int()
    return pd.DataFrame({
        "эффект, $": regression.params,
        "от": interval[0],
        "до": interval[1],
        "p-value": regression.pvalues,
    }).drop("const")


def hour_dummies(hour):
    return pd.get_dummies(hour.round(), prefix="hour", drop_first=True, dtype=float)


def partial_correlations(hourly, features, already_known):
    """Связь с ценой, которая остаётся после учёта already_known и часа суток."""
    links = {}
    for feature in features:
        known = hourly[["target_fmm_hour", feature, *already_known, "hour"]].dropna()
        ranks = known[["target_fmm_hour", feature, *already_known]].rank()
        explained_by = sm.add_constant(ranks[already_known].join(hour_dummies(known["hour"])))
        unexplained_price = sm.OLS(ranks["target_fmm_hour"], explained_by).fit().resid
        unexplained_feature = sm.OLS(ranks[feature], explained_by).fit().resid
        links[feature] = unexplained_price.corr(unexplained_feature)
    return pd.Series(links, name="частная корреляция").sort_values(key=abs, ascending=False)
