import os
import requests
import pandas as pd

from datetime import datetime
from zoneinfo import ZoneInfo

from google.transit import gtfs_realtime_pb2

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


API_URL = (
    "https://dts-backend.transportstack.in/api/dataset/otd/get-file"
    "?agency=delhi-buses&category=realtime_gtfs&filename=VehiclePositions.pb"
)


def collect_vehicle_data(api_key):

    print("Fetching Delhi bus realtime data...")

    try:
        response = requests.get(
            API_URL,
            headers={"x-api-key": api_key},
            timeout=(15, 90)
        )
    except requests.RequestException as exc:
        # Do not print the request URL: it contains the API key.
        raise RuntimeError(
            f"Delhi bus feed request failed ({type(exc).__name__})."
        ) from None

    if not response.ok:
        hint = " Check the API key." if response.status_code in (401, 403) else " Try again later."
        # Requests' default HTTPError includes the full URL and query string.
        raise RuntimeError(
            f"Delhi bus feed returned HTTP {response.status_code}.{hint}"
        )

    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(response.content)

    print(
        "Entities received:",
        len(feed.entity)
    )

    records = []

    for entity in feed.entity:

        if not entity.HasField("vehicle"):
            continue

        vehicle = entity.vehicle

        trip = vehicle.trip
        position = vehicle.position
        vehicle_descriptor = vehicle.vehicle

        records.append({
            "entity_id": entity.id,

            "trip_trip_id": (
                trip.trip_id
                if trip.HasField("trip_id")
                else ""
            ),

            "trip_start_time": (
                trip.start_time
                if trip.HasField("start_time")
                else ""
            ),

            "trip_start_date": (
                trip.start_date
                if trip.HasField("start_date")
                else ""
            ),

            "trip_schedule_relationship": (
                str(trip.schedule_relationship)
                if trip.HasField("schedule_relationship")
                else ""
            ),

            "trip_route_id": (
                trip.route_id
                if trip.HasField("route_id")
                else ""
            ),

            "position_latitude": (
                position.latitude
                if position.HasField("latitude")
                else ""
            ),

            "position_longitude": (
                position.longitude
                if position.HasField("longitude")
                else ""
            ),

            "position_speed": (
                position.speed
                if position.HasField("speed")
                else ""
            ),

            "timestamp": (
                vehicle.timestamp
                if vehicle.HasField("timestamp")
                else ""
            ),

            "vehicle_id": (
                vehicle_descriptor.id
                if vehicle_descriptor.HasField("id")
                else ""
            ),

            "vehicle_label": (
                vehicle_descriptor.label
                if vehicle_descriptor.HasField("label")
                else ""
            )
        })

    return pd.DataFrame(records)


def main():

    api_key = os.environ.get("DELHI_API_KEY")

    if not api_key:
        raise Exception(
            "DELHI_API_KEY environment variable is missing."
        )

    india = ZoneInfo("Asia/Kolkata")
    now = datetime.now(india)

    date_folder_name = now.strftime("%d %b %Y")
    snapshot_filename = (
        f"snapshot_{now.strftime('%H-%M-%S')}.csv"
    )

    # --------------------------------------------------
    # Collect data
    # --------------------------------------------------

    df = collect_vehicle_data(api_key)

    if df.empty:
        print("No vehicle data received.")

        return

    print(
        "Records collected:",
        len(df)
    )

    df["collected_at"] = now.isoformat(timespec="seconds")

    # --------------------------------------------------
    # Save the snapshot locally. The daily compiler publishes it to Hugging Face.
    # --------------------------------------------------

    day_dir = os.path.join(
        PROJECT_DIR,
        "data",
        "raw",
        now.strftime("%Y-%m-%d")
    )
    os.makedirs(day_dir, exist_ok=True)

    local_path = os.path.join(
        day_dir,
        snapshot_filename
    )

    df.to_csv(
        local_path,
        index=False
    )

    print(
        "CSV snapshot created:",
        local_path
    )

    print()
    print("Collection successful!")
    print("Date:", date_folder_name)
    print("Records:", len(df))
    print("Saved locally for daily Hugging Face publishing:", local_path)


if __name__ == "__main__":
    main()
