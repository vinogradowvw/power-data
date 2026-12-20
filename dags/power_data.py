from datetime import datetime, timedelta

from airflow.providers.standard.operators.latest_only import LatestOnlyOperator
from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG
from airflow.timetables.trigger import CronTriggerTimetable
from tasks import dataset, oasis, report, weather

with DAG(
    "power_data",
    description="Цены рынка Калифорнии: сбор за вчера, датасеты и отчёты",
    # 03:00 в Калифорнии: вчерашние сутки уже опубликованы всеми источниками.
    schedule=CronTriggerTimetable("0 3 * * *", timezone="America/Los_Angeles"),
    start_date=datetime(2024, 3, 1),
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,  # по одному таску за раз: OASIS ограничивает частоту запросов
    default_args={"retries": 2, "retry_delay": timedelta(minutes=10)},
):
    collect_oasis = [
        PythonOperator(
            task_id=f"collect_{name}",
            python_callable=oasis.collect_day,
            op_kwargs={"report": name},
        )
        for name in oasis.REPORTS
    ]
    collect_weather = PythonOperator(
        task_id="collect_weather_forecast", python_callable=weather.collect_day
    )

    # При догрузке истории датасет и отчёты строятся один раз, а не за каждый день.
    only_latest_day = LatestOnlyOperator(task_id="only_latest_day")
    build_dataset = PythonOperator(task_id="build_dataset", python_callable=dataset.build_dataset)
    build_hourly = PythonOperator(task_id="build_hourly_dataset", python_callable=dataset.build_hourly)
    reports = [
        PythonOperator(task_id=f"report_{hub}", python_callable=report.report_for_hub, op_kwargs={"hub": hub})
        for hub in report.HUBS
    ]

    [*collect_oasis, collect_weather] >> only_latest_day >> build_dataset >> build_hourly >> reports
