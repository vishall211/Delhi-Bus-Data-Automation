"""Publish completed days as one Parquet file on Hugging Face."""

import argparse
import os
import shutil
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"
COMPILED_DIR = PROJECT_DIR / "data" / "compiled"
sys.path.insert(0, str(PROJECT_DIR / "Collector"))

from huggingface import ensure_public_dataset, get_hf_api, upload_daily_file

CSV_TYPES = {
    "entity_id": pa.string(),
    "trip_trip_id": pa.string(),
    "trip_start_time": pa.string(),
    "trip_start_date": pa.string(),
    "trip_schedule_relationship": pa.string(),
    "trip_route_id": pa.string(),
    "position_latitude": pa.float64(),
    "position_longitude": pa.float64(),
    "position_speed": pa.float64(),
    "timestamp": pa.int64(),
    "vehicle_id": pa.string(),
    "vehicle_label": pa.string(),
    "collected_at": pa.string(),
}


def compile_day(day: date) -> Optional[Path]:
    """Combine a day's CSV snapshots into a Parquet file."""
    source_dir = RAW_DIR / day.isoformat()
    snapshots = sorted(source_dir.glob("snapshot_*.csv"))
    if not snapshots:
        print(f"No snapshots found for {day.isoformat()}.")
        return None

    COMPILED_DIR.mkdir(parents=True, exist_ok=True)
    output_path = COMPILED_DIR / f"{day.isoformat()}.parquet"
    temporary_path = COMPILED_DIR / f"{day.isoformat()}.parquet.tmp"
    writer = None
    expected_schema = None
    row_count = 0

    try:
        for snapshot in snapshots:
            table = pacsv.read_csv(
                snapshot,
                convert_options=pacsv.ConvertOptions(
                    column_types=CSV_TYPES,
                    strings_can_be_null=True,
                ),
            )
            if table.num_rows == 0:
                continue
            if writer is None:
                expected_schema = table.schema
                writer = pq.ParquetWriter(
                    temporary_path,
                    table.schema,
                    compression="zstd",
                )
            elif table.schema != expected_schema:
                table = table.select(expected_schema.names).cast(expected_schema)
            writer.write_table(table)
            row_count += table.num_rows
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise
    finally:
        if writer is not None:
            writer.close()

    if row_count == 0:
        temporary_path.unlink(missing_ok=True)
        print(f"Snapshots for {day.isoformat()} contain no rows.")
        return None

    os.replace(temporary_path, output_path)
    size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"Compiled {row_count:,} rows from {len(snapshots)} snapshots ({size_mb:.2f} MB).")
    return output_path


def completed_days() -> list[date]:
    """Return local days before today, which are ready for publishing."""
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    days = []
    if not RAW_DIR.exists():
        return days
    for folder in sorted(RAW_DIR.iterdir()):
        if not folder.is_dir():
            continue
        try:
            day = date.fromisoformat(folder.name)
        except ValueError:
            continue
        if day < today:
            days.append(day)
    return days


def publish_day(day: date, api, repo_id: str) -> None:
    source_dir = RAW_DIR / day.isoformat()
    if api.file_exists(
        repo_id=repo_id,
        repo_type="dataset",
        filename=f"data/{day.isoformat()}.parquet",
    ):
        print(f"{day.isoformat()} is already published; removing local snapshots.")
        (COMPILED_DIR / f"{day.isoformat()}.parquet").unlink(missing_ok=True)
        shutil.rmtree(source_dir)
        return

    output_path = compile_day(day)
    if output_path is None:
        return

    # Delete the raw files only after the public upload succeeds.
    upload_daily_file(api, repo_id, output_path, day)
    output_path.unlink(missing_ok=True)
    shutil.rmtree(source_dir)
    print(f"Published {day.isoformat()} to https://huggingface.co/datasets/{repo_id}.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--date",
        type=date.fromisoformat,
        help="Publish one completed day (YYYY-MM-DD).",
    )
    args = parser.parse_args()

    days = [args.date] if args.date else completed_days()
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    if args.date and args.date >= today:
        parser.error("Only completed days before today can be published.")
    if not days:
        print("No completed days are waiting to publish.")
        return

    api, repo_id = get_hf_api()
    ensure_public_dataset(api, repo_id)
    for day in days:
        publish_day(day, api, repo_id)

    if RAW_DIR.exists() and not any(RAW_DIR.iterdir()):
        RAW_DIR.rmdir()
    if COMPILED_DIR.exists() and not any(COMPILED_DIR.iterdir()):
        COMPILED_DIR.rmdir()


if __name__ == "__main__":
    main()
