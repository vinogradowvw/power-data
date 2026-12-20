import pandas as pd

SIGNIFICANT_P = 0.05
NOTICEABLE_CORRELATION = 0.1


def verdict(*conditions):
    if all(conditions):
        return "согласуется"
    return "частично" if any(conditions) else "не согласуется"


def has_positive_effect(regression, factor):
    return regression.params[factor] > 0 and regression.pvalues[factor] < SIGNIFICANT_P


def describe_effect(regression, factor):
    return f"эффект {regression.params[factor]} $, p-value {regression.pvalues[factor]}"


def net_load_drives_price(regression, correlations):
    net_load, total_load = correlations["net_load_fcst"], correlations["load_fcst"]
    return (
        verdict(has_positive_effect(regression, "net_load_fcst"), abs(net_load) > abs(total_load)),
        describe_effect(regression, "net_load_fcst"),
    )


def gas_drives_price(regression):
    return verdict(has_positive_effect(regression, "gas_unit_cost")), describe_effect(regression, "gas_unit_cost")


def features_add_information(partial_correlations):
    strongest = partial_correlations.abs().idxmax()
    link = partial_correlations[strongest]
    return verdict(abs(link) > NOTICEABLE_CORRELATION), f"сильнее всех {strongest}: {link}"


def summary_table(conclusions):
    df = pd.DataFrame.from_dict(conclusions, orient="index", columns=["данные", "основание"])
    return df.rename_axis("гипотеза")
