import logging

log = logging.getLogger(__name__)

LARGEST_SHARE_OF_MISSING_TARGETS = 0.02
NOTICEABLE_SHARE_OF_MISSING = 0.05


def check_final_table(df, expected_rows, targets=("target_fmm",)):
    report_missing(df)
    problems = find_problems(df, expected_rows, targets)
    if problems:
        raise ValueError("проверка итоговой таблицы не пройдена: " + "; ".join(problems))
    log.info("проверки итоговой таблицы пройдены")


def find_problems(df, expected_rows, targets):
    problems = []
    if len(df) != expected_rows:
        problems.append(f"строк {len(df)}, ожидали {expected_rows}")
    if df["ts"].duplicated().any():
        problems.append("есть повторы ts")
    for target in targets:
        missing_share = df[target].isna().mean()
        if missing_share > LARGEST_SHARE_OF_MISSING_TARGETS:
            problems.append(f"{target}: доля пропусков {missing_share}")
    empty_columns = [column for column in df if df[column].isna().all()]
    if empty_columns:
        problems.append(f"полностью пустые колонки: {empty_columns}")
    return problems


def report_missing(df):
    missing_share = df.isna().mean().sort_values(ascending=False)
    for column, share in missing_share[missing_share > NOTICEABLE_SHARE_OF_MISSING].items():
        log.warning("доля пропусков в %s: %s", column, share)
    log.info("таблица: %d строк, %d колонок, средняя доля пропусков %s",
             len(df), df.shape[1], missing_share.mean())
