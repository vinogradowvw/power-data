FROM apache/airflow:3.4.1-python3.13

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
