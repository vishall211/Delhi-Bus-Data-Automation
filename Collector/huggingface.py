import os
from datetime import date
from pathlib import Path

from huggingface_hub import HfApi


DATASET_CARD = """---
pretty_name: Delhi Bus GTFS-RT Vehicle Positions
---

# Delhi Bus GTFS-Realtime Vehicle Positions

This dataset contains Delhi bus location updates from the Delhi Open Transit
Data real-time vehicle feed. The collector checks for updates every five
minutes. Each completed day is saved as one Parquet file at
`data/YYYY-MM-DD.parquet`. Rows are kept as received, including repeated bus
observations.

The `timestamp` field is the vehicle feed timestamp (Unix seconds). The
`collected_at` field is the collector's observation time in Asia/Kolkata.
Coordinates are the public-transit vehicle positions provided by the source.

Source: https://otd.delhi.gov.in/

The source API's licence and reuse rules apply. Check them before reusing this
data.
"""

DEFAULT_DATASET_REPO = "Vishall211/Delhi_Bus_GTFS-RT_Position"


def get_hf_api():
    token = os.environ.get("HF_TOKEN")
    repo_id = os.environ.get("HF_DATASET_REPO")
    if not token:
        raise RuntimeError("HF_TOKEN is required to publish the dataset.")
    api = HfApi(token=token)
    if not repo_id:
        repo_id = DEFAULT_DATASET_REPO
    if "/" not in repo_id:
        raise RuntimeError("HF_DATASET_REPO must use the owner/repo format.")
    return api, repo_id


def ensure_public_dataset(api, repo_id):
    api.create_repo(
        repo_id=repo_id,
        repo_type="dataset",
        private=False,
        exist_ok=True,
    )
    info = api.repo_info(repo_id=repo_id, repo_type="dataset")
    if info.private:
        raise RuntimeError(
            f"Dataset {repo_id} is private. Create a public dataset repo or "
            "change its visibility in Hugging Face settings first."
        )

    if not api.file_exists(
        repo_id=repo_id,
        repo_type="dataset",
        filename="README.md",
    ):
        api.upload_file(
            path_or_fileobj=DATASET_CARD.encode("utf-8"),
            path_in_repo="README.md",
            repo_id=repo_id,
            repo_type="dataset",
            commit_message="Add dataset description and source notes",
        )


def upload_daily_file(api, repo_id: str, local_path: Path, day: date) -> str:
    path_in_repo = f"data/{day.isoformat()}.parquet"
    api.upload_file(
        path_or_fileobj=str(local_path),
        path_in_repo=path_in_repo,
        repo_id=repo_id,
        repo_type="dataset",
        commit_message=f"Publish Delhi bus positions for {day.isoformat()}",
    )
    return path_in_repo
