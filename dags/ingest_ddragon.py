from datetime import datetime

from airflow import DAG, Asset
from airflow.decorators import task
from airflow.models import Param

from src.extractors.DataDragonExtractor import DataDragonExtractor
from src.loaders.MinIOLoader import MinIOLoader


DDRAGON_BRONZE = Asset("minio://league-of-statistics/bronze/ddragon/")

with DAG(
    dag_id="ingest_ddragon",
    start_date=datetime(2024, 6, 1),
    schedule="@daily",
    catchup=False,
    params={
        "sync_all_versions": Param(
            default=False,
            type="boolean",
            description="If True, syncs all available versions instead of just the latest one.",
        ),
        "max_versions": Param(
            default=5,
            type="integer",
            description="Maximum number of versions to sync when sync_all_versions is True.",
        ),
    },
) as dag:

    @task(queue="bronze")
    def ingest_version(version: str) -> dict:
        extractor = DataDragonExtractor()
        loader = MinIOLoader(
            endpoint="minio:9000",
            access_key="admin",
            secret_key="admin123",
        )

        print(f"Processing version: {version}")

        champions_summary = extractor.get_champions(version)
        items_summary = extractor.get_items(version)
        runes_summary = extractor.get_runes(version)

        base_path = f"bronze/ddragon/patch={version}/"
        loader.upload(champions_summary, f"{base_path}champions/_index.json", file_format="json")
        loader.upload(items_summary, f"{base_path}items/_index.json", file_format="json")
        loader.upload(runes_summary, f"{base_path}runes/_index.json", file_format="json")

        for champ_id in champions_summary["data"]:
            champ_data = extractor.get_champion_detail(version, champ_id)
            loader.upload(champ_data, f"{base_path}champions/{champ_id}.json", file_format="json")

        print(f"Data for version {version} ingested successfully.")

        return {"status": "success", "version": version}

    @task(queue="bronze")
    def get_version_to_process(**context) -> list[str]:
        extractor = DataDragonExtractor()
        loader = MinIOLoader(
            endpoint="minio:9000",
            access_key="admin",
            secret_key="admin123",
        )

        params = context["params"]
        sync_all = params.get("sync_all_versions", False)
        max_versions = params.get("max_versions", 5)

        all_versions = extractor.get_versions()

        if not sync_all:
            if loader.prefix_exists(f"bronze/ddragon/patch={all_versions[0]}/"):
                print(
                    f"Data for version {all_versions[0]} already exists in MinIO. Skipping ingestion."
                )
                return []
            return [all_versions[0]]

        missing_versions = []
        for version in all_versions[:max_versions]:
            if not loader.prefix_exists(f"bronze/ddragon/patch={version}/"):
                missing_versions.append(version)
            else:
                print(f"Data for version {version} already exists in MinIO. Skipping ingestion.")

        print(f"Versions to be ingested: {missing_versions}")
        return missing_versions
    
    @task(queue="bronze", outlets=[DDRAGON_BRONZE])
    def finalize_ingestion(results: list[dict]):
        successful_versions = [res["version"] for res in results if res["status"] == "success"]
        print(f"Ingestion completed for versions: {successful_versions}")

    versions = get_version_to_process()
    results = ingest_version.expand(version=versions)
    finalize_ingestion(results)
