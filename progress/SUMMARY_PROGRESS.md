# Project progress

## Earlier setups

- **Phase 1 — GitHub Actions:** The first collector used GitHub's scheduled workflow. The schedule could run late, and a full hosted runner had to start for every five-minute collection.
- **Phase 2 — External schedule and GitHub Actions:** An external scheduler started the same hosted workflow. The free Actions minutes ran out because the project launched a job every five minutes. The external schedule did not remove the per-run cost.
- **Phase 3 — Oracle and Google Drive:** Collection moved to an Oracle VM. Data stopped appearing in Drive after October 2026. We could not confirm the exact reason. The old Drive files remain available in Drive for manual download.

The old Drive upload code, its Google API dependencies, and the unused GitHub Actions workflow have been removed. The earlier phase notes remain as history.

## Current setup — Phase 4

The live collector is on an Oracle `VM.Standard.E2.1.Micro` VM in Mumbai. Oracle marks this shape Always Free eligible. It is designed to collect every five minutes and check for completed days every ten minutes. Completed days are saved as Parquet files in the public Hugging Face dataset.

Local snapshots stay on the VM until Hugging Face confirms the daily upload. After a successful upload, the VM removes that day's snapshots and temporary Parquet file. Failed uploads are retried later.

The VM's old replacement candidate was terminated after the new collector was verified. Its attached boot volume was selected for permanent deletion. The live VM is named `delhi-bus-collector`.

On 7 December the old Delhi feed address began returning errors. On 9 December, the collector was moved to the Transport Stack gateway and changed to send the API key in the `x-api-key` header. A live run saved 5,675 records to the VM. Both timers are active again. The 9 December daily Parquet file will be published after that day ends; the upload has not yet been confirmed.

## Setup problems and fixes

1. **Oracle could not create another VCN.** The first launch failed because the tenancy had reached its VCN limit. We reused the existing Mumbai VCN and subnet.
2. **The VM's package install took a long time.** Ubuntu was updating packages and held its package lock. We waited for that update to finish, then reran the installer.
3. **The downloaded SSH key had broad file permissions.** SSH refused to use it. The setup helper now makes a temporary private copy with safe permissions and removes it after use.
4. **The collector needed two private credentials.** The Delhi API key and Hugging Face token are entered through hidden prompts. They are stored in a root-owned file on the VM, not in the project or GitHub.
5. **The first day cannot be published before it is complete.** The publisher leaves today's snapshots on the VM and waits until the next day. It then makes one Parquet file and retries if the upload fails.

## Checks completed on 6 December 2026

- Both systemd timers were active.
- A live collection completed and saved 394 and 395 bus records in two snapshots.
- The Hugging Face token authenticated successfully.
- The dataset was confirmed public.
- No complete daily Parquet file had uploaded yet because the current collection day was still in progress.

## Free service notes

The selected Oracle shape is marked Always Free eligible, and the Hugging Face dataset is public. Free service is subject to each provider's limits. Oracle can reclaim idle free VMs, and Hugging Face storage is not unlimited. Do not choose paid cloud resources to bypass an Oracle limit.
