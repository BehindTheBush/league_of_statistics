import os

from pyspark.sql import SparkSession


def create_spark_session(
    app_name: str,
    master: str = "spark://spark-master:7077",
    minio_endpoint: str | None = None,
    minio_access_key: str | None = None,
    minio_secret_key: str | None = None,
) -> SparkSession:
    minio_endpoint = minio_endpoint or os.getenv("MINIO_ENDPOINT", "minio:9000")
    minio_access_key = minio_access_key or os.getenv("MINIO_ACCESS_KEY", "admin")
    minio_secret_key = minio_secret_key or os.getenv("MINIO_SECRET_KEY", "admin123")

    return (
        SparkSession.builder
        .appName(app_name)
        .master(master)
        .config("spark.hadoop.fs.s3a.endpoint", f"http://{minio_endpoint}")
        .config("spark.hadoop.fs.s3a.access.key", minio_access_key)
        .config("spark.hadoop.fs.s3a.secret.key", minio_secret_key)
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
        .getOrCreate()
    )
