import io
import logging
from concurrent.futures import ThreadPoolExecutor

import boto3
import pandas as pd
from botocore.config import Config
from botocore.exceptions import ClientError

from power import config

log = logging.getLogger(__name__)

PARALLEL_READS = 16
MISSING_CODES = ("404", "NoSuchKey", "NoSuchBucket")


def final_dataset_key(hub):
    return f"final/{hub}/dataset.parquet"


def hourly_dataset_key(hub):
    return f"final/{hub}/dataset_hourly.parquet"


def is_missing(error):
    return error.response["Error"]["Code"] in MISSING_CODES


class Storage:
    def __init__(self, bucket=config.S3_BUCKET):
        self.bucket = bucket
        self.s3 = boto3.client(
            "s3",
            endpoint_url=config.S3_ENDPOINT,
            aws_access_key_id=config.S3_ACCESS_KEY,
            aws_secret_access_key=config.S3_SECRET_KEY,
            region_name="us-east-1",
            config=Config(max_pool_connections=PARALLEL_READS),
        )
        self._create_bucket_if_missing()

    def write_dataframe(self, key, df, metadata):
        content = df.to_parquet(index=False)
        self.s3.put_object(Bucket=self.bucket, Key=key, Body=content, Metadata=metadata)
        log.info("сохранено %s: %d строк, %d КБ", key, len(df), len(content) // 1024)

    def read_dataframe(self, key):
        content = self.s3.get_object(Bucket=self.bucket, Key=key)["Body"].read()
        return pd.read_parquet(io.BytesIO(content))

    def read_raw(self, dataset):
        """Склеивает файлы всех дней одного набора данных."""
        keys = self._list_keys(f"raw/{dataset}/")
        if not keys:
            raise FileNotFoundError(f"в хранилище нет данных raw/{dataset}, сначала запустите сбор")
        with ThreadPoolExecutor(max_workers=PARALLEL_READS) as pool:
            tables = list(pool.map(self.read_dataframe, keys))
        return pd.concat(tables, ignore_index=True)

    def read_metadata(self, key):
        """Метаданные файла или None, если его нет."""
        try:
            description = self.s3.head_object(Bucket=self.bucket, Key=key)
        except ClientError as error:
            if is_missing(error):
                return None
            raise
        return description["Metadata"]

    def upload_file(self, key, path):
        self.s3.upload_file(str(path), self.bucket, key)
        log.info("сохранено %s", key)

    def _list_keys(self, prefix):
        pages = self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=prefix)
        return sorted(item["Key"] for page in pages for item in page.get("Contents", []))

    def _create_bucket_if_missing(self):
        try:
            self.s3.head_bucket(Bucket=self.bucket)
        except ClientError as error:
            if not is_missing(error):
                raise
            self.s3.create_bucket(Bucket=self.bucket)
            log.info("создан бакет %s", self.bucket)
