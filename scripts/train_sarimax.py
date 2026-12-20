import matplotlib.pyplot as plt

from power.analysis.dataset import load_hourly_series
from power.modeling.sarimax import evaluate_model, fit_model, split_train_test

HUB = "NP15"
FEATURES = ["dam_lmp", "net_load_fcst", "gas_unit_cost"]
ORDER = (1, 0, 1)
SEASONAL_ORDER = (1, 0, 1, 24)

if __name__ == "__main__":
    df = load_hourly_series(HUB)
    # SARIMAX не принимает пропуски в признаках: короткие заполняем последним значением, начало периода отбрасываем
    df[FEATURES] = df[FEATURES].ffill()
    df = df.dropna(subset=FEATURES).asfreq("h")

    train, test = split_train_test(df)
    fitted = fit_model(train, FEATURES, ORDER, SEASONAL_ORDER)
    plt.savefig(f"reports/sarimax_{HUB}_diagnostics.png")

    evaluate_model(fitted, train, test, FEATURES)
    plt.savefig(f"reports/sarimax_{HUB}_forecast.png")
