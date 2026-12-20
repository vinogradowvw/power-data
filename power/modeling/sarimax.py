import matplotlib.pyplot as plt
from statsmodels.tsa.statespace.sarimax import SARIMAX

TARGET = "target_fmm_hour"


def split_train_test(df, train_share=0.8):
    """Делим по времени: первые 80% часов - трейн, остальные - тест."""
    split = int(len(df) * train_share)
    return df.iloc[:split], df.iloc[split:]


def scale(df, train, features):
    """Среднее и разброс берём только с трейна. Без масштабирования оптимизатор останавливается слишком рано."""
    x, x_train = df[features].astype(float), train[features].astype(float)
    return (x - x_train.mean()) / x_train.std()


def fit_model(train, features, order, seasonal_order):
    model = SARIMAX(
        train[TARGET],
        exog=scale(train, train, features),
        order=order,
        seasonal_order=seasonal_order,
        trend="c"
    )
    # сначала берем оценку параметров
    params = model.fit(disp=False, low_memory=True, maxiter=200).params
    # потом делаем предсказания на трейн части
    # (в таком порядке тратится меньше памяти, в WSL с другими процессами не помещалось)
    fitted = model.filter(params)
    print(fitted.summary())
    fitted.plot_diagnostics(figsize=(12, 8))
    return fitted


def evaluate_model(fitted, train, test, features):
    """Прогноз на один час вперёд: параметры с трейна, цены всех прошлых часов известны."""
    fact = test[TARGET]
    prediction = fitted.extend(fact, exog=scale(test, train, features)).fittedvalues

    error = fact - prediction
    print("MAE:", error.abs().mean())
    print("MSE:", (error ** 2).mean())
    print("MAPE, %:", 100 * (error / fact).abs().mean())

    plt.figure(figsize=(12, 4))
    plt.plot(fact, label="факт")
    plt.plot(prediction, label="предсказание", alpha=0.7)
    plt.ylabel("Цена, $/МВтч")
    plt.legend()
    return prediction
