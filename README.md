# Delhi Bus Data Automation

This project saves live Delhi bus positions every five minutes. At the end of each day, it combines the snapshots into one Parquet file and uploads that file to the public Hugging Face dataset:

[Vishall211/Delhi_Bus_GTFS-RT_Position](https://huggingface.co/datasets/Vishall211/Delhi_Bus_GTFS-RT_Position)

## How it works

1. The Oracle VM checks the Delhi Open Transit feed every five minutes.
2. Each check saves a CSV snapshot on the VM under `data/raw/YYYY-MM-DD/`.
3. Every ten minutes, the publisher checks for finished days.
4. It combines each finished day into `data/YYYY-MM-DD.parquet` and uploads it to Hugging Face.
5. After Hugging Face confirms the upload, the VM deletes that day's snapshots and temporary Parquet file.

If an upload fails, the VM keeps the local files and tries again later. A day is not published before it is complete. The project keeps one Parquet file for each date in the dataset.

## Current setup

- Oracle VM in Mumbai, running Ubuntu 24.04 on `VM.Standard.E2.1.Micro`.
- The VM is marked Always Free eligible in Oracle Cloud.
- Hugging Face authentication works, and the target dataset is public.
- Both the five-minute collection timer and the ten-minute publishing timer are active.
- The collector now uses the Transport Stack gateway and sends the Delhi API key in the `x-api-key` header. On 9 December 2026, it saved 5,675 vehicle records in a local snapshot. The day's Parquet file is published after the day ends.
- The latest published file may still be `data/2026-12-06.parquet` until the next full collection day is compiled and uploaded. No snapshots were found for 7 December.
- The previous Oracle VM was terminated after the new collector worked. Its attached boot volume was selected for permanent deletion.

The Google Drive files from the older setup were left untouched for manual download. Google Drive is no longer used by this project.

## Free service limits

The VM shape is Always Free eligible, but Oracle can have limited capacity and can reclaim idle free VMs. Keep the VM in the tenancy's home region and check the Always Free label and storage limits in the console. Do not upgrade to a paid shape to get past a quota or capacity error.

Hugging Face supports public datasets on its free Hub plan within current storage and usage limits. It is not unlimited storage or a guarantee of uninterrupted service. Check [Oracle Always Free limits](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) and [Hugging Face storage limits](https://huggingface.co/docs/hub/storage-limits) before expanding the project.

## Data fields

Each row is one bus position observation. Repeated observations of the same bus are kept.

| Field | Meaning |
|---|---|
| `entity_id` | Feed entity identifier |
| `trip_trip_id` | Trip identifier, when provided |
| `trip_start_time` | Scheduled trip start time, when provided |
| `trip_start_date` | Trip date, when provided |
| `trip_schedule_relationship` | GTFS trip relationship value |
| `trip_route_id` | Route identifier, when provided |
| `position_latitude` | Latitude from the feed |
| `position_longitude` | Longitude from the feed |
| `position_speed` | Speed in metres per second, when provided |
| `timestamp` | Feed timestamp in Unix seconds |
| `vehicle_id` | Vehicle identifier, when provided |
| `vehicle_label` | Vehicle label, when provided |
| `collected_at` | Time this project received the feed, in India time |

## Secrets and keys

The collector needs a Delhi API key and a Hugging Face token with write access to the dataset. It requests vehicle positions from the Transport Stack gateway and sends the Delhi API key in the `x-api-key` header. On the VM, both tokens are stored in `/etc/delhi-bus-collector.env`, owned by root and readable only by root. The SSH private key stays on the owner's Mac.

Never commit API keys, Hugging Face tokens, SSH private keys, OAuth files, or generated data to GitHub. The `.gitignore` file excludes these items.

## Install on another Oracle Ubuntu VM

The live VM is already set up. These steps are for a replacement VM:

1. Create an Ubuntu VM with the `VM.Standard.E2.1.Micro` shape in the tenancy's home region. Check that Oracle marks it Always Free eligible.
2. Download and keep the SSH private key. Add an SSH ingress rule for your own public IP on port 22.
3. From the project folder on your Mac, copy the project files to the VM. Replace the key path and IP address with your own:

   ```bash
   ssh -i /path/to/oracle-private-key ubuntu@VM_PUBLIC_IP 'mkdir -p ~/delhi-bus-project'
   scp -i /path/to/oracle-private-key -r Collector Compiler deploy requirements.txt ubuntu@VM_PUBLIC_IP:~/delhi-bus-project/
   ```

4. Install the collector and timers:

   ```bash
   ssh -i /path/to/oracle-private-key ubuntu@VM_PUBLIC_IP
   cd ~/delhi-bus-project
   sudo bash deploy/oracle/install.sh
   exit
   ```

5. Create or rotate the Delhi API key and create a Hugging Face write token scoped to the dataset. Do not share either token in chat.
6. From the project folder on your Mac, run:

   ```bash
   bash deploy/oracle/set-secrets.sh
   ```

   Enter the VM address and private key path when asked. The helper does not display the API key or Hugging Face token while you type. It sends them over SSH and enables both timers.

If only the Delhi API key needs replacing, use this helper instead. It keeps the existing Hugging Face token on the VM:

```bash
bash deploy/oracle/update-api-key.sh
```

Enter the VM address and private key path, then type the new API key at the hidden prompt. Do not paste it into chat.

7. Check the schedule:

   ```bash
   ssh -i /path/to/oracle-private-key ubuntu@VM_PUBLIC_IP \
     'systemctl list-timers "delhi-bus-*"'
   ```

## Project files

- `Collector/Collect.py` fetches and saves each five-minute snapshot.
- `Collector/huggingface.py` connects to the Hugging Face dataset.
- `Compiler/Compile.py` combines and publishes completed days.
- `deploy/oracle/` contains the Oracle install helper, secret setup helper, and systemd schedules.
- `progress/` contains a plain-language record of earlier setups, problems, and fixes.

## Data source

Bus locations come from the Delhi bus real-time feed provided through [Transport Stack](https://delhi.transportstack.in/data-services/datadetails/7). Follow the source's terms when reusing or sharing the data.
