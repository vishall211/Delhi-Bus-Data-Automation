# Phase 4: Oracle VM and Hugging Face

**Started:** 6 December 2026

**Status:** Collector and publisher timers active as of 9 December 2026

## Goal

Collect Delhi bus locations every five minutes, save one Parquet file per day, and keep the finished files in a public Hugging Face dataset. Keep the cloud setup on free-eligible services.

## How it runs

1. A small Oracle VM in Mumbai runs `Collector/Collect.py` every five minutes.
2. Each run saves a CSV snapshot on the VM under `data/raw/YYYY-MM-DD/`.
3. A second timer checks every ten minutes for dates that have ended.
4. `Compiler/Compile.py` combines each finished date into a Parquet file and uploads it to Hugging Face.
5. The VM deletes that date's local snapshots and temporary Parquet file only after the upload succeeds. If the upload fails, the local files stay and the next check retries.

The current day's data is not uploaded early. The first complete daily file is expected after the first collection day ends.

## Services used

- **Oracle Cloud:** `VM.Standard.E2.1.Micro` in the Mumbai home region, running Ubuntu 24.04. Oracle marked the instance Always Free eligible.
- **Hugging Face:** Public dataset at [Vishall211/Delhi_Bus_GTFS-RT_Position](https://huggingface.co/datasets/Vishall211/Delhi_Bus_GTFS-RT_Position).
- **Schedules:** systemd timers run collection every five minutes and publishing checks every ten minutes.

The SSH private key stays on the owner's Mac. The Delhi API key and Hugging Face token are stored in `/etc/delhi-bus-collector.env` on the VM. That file is owned by root and has mode `600`. None of these secrets are part of the project or GitHub.

## Problems we faced and how we fixed them

### Oracle VCN limit

The first VM creation attempt failed because the tenancy had reached its Virtual Cloud Network limit. We chose the existing VCN and subnet instead of creating another network. The new VM then launched successfully.

### Long Ubuntu package update

The installer began an Ubuntu package update. It took a while and held the package manager lock, so a second installer attempt failed. We waited for the update to finish, then ran the installer again. The software and timers installed successfully.

### SSH key permissions

The downloaded private key was readable by other local users, so SSH refused it. The secret setup helper now copies the key to a temporary file with private permissions, uses that copy, then removes it.

### Keeping credentials out of the project

The helper asks for both credentials without showing them on screen. It sends them over SSH and writes them to the root-only settings file on the VM. The tokens were not added to source files or GitHub.

### Replacing the old VM

We kept the old VM until the replacement collected data successfully. After verification, the old `delhi-bus-collector-new` VM was terminated, and permanent deletion of its attached boot volume was selected. The new collector remains running.

## Checks completed

- The new VM is running on the Always Free eligible Micro shape.
- The five-minute collector and ten-minute publisher timers were enabled.
- Two live collection runs saved 394 and 395 records.
- Hugging Face authentication succeeded, and the target dataset was confirmed public.
- No daily Parquet file had been uploaded during the check because the collection day was not over yet.

## Incident on 7–8 December 2026

The Delhi feed began returning `401 Unauthorized` for the saved API key. Collection runs failed, so no snapshots were saved for 7 December. The Hugging Face dataset still has `data/2026-12-06.parquet` as its latest daily file. Today's data cannot be uploaded while collection is failing.

We paused the five-minute collector timer to stop repeated failed requests. The publisher timer remains active. The log showed the full feed URL, which includes the API key, so the collector code is being changed to report the HTTP status without printing the URL.

On 9 December, the collector was changed to use the Transport Stack gateway. The API key is now sent in the `x-api-key` header. The updated script was copied to the VM, and the key saved in the local `credentials.py` file was installed in the VM's protected environment file. A first collection then saved 5,675 vehicle records for 9 December. Both timers are active again. The 9 December Parquet file will be created and uploaded after the collection day ends.

During the key update, a formatting mistake briefly merged the VM's environment settings into one line. We caught it by checking the file structure, restored the separate settings without displaying or replacing the Hugging Face token, and confirmed the collector could run.

## Free service limits

The chosen Oracle shape is Always Free eligible, and Hugging Face supports public datasets under its free limits. Neither provider promises unlimited storage or uninterrupted uptime. Oracle can reclaim idle free VMs. Keep an eye on the Oracle console and stay within the free storage and network limits.
