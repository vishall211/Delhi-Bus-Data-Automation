# Phase 3: Oracle VM and Google Drive

This version moved collection from GitHub Actions to an Oracle VM in Mumbai. It checked the Delhi bus feed every five minutes and saved daily files in Google Drive.

## What went wrong

The Google Drive folder stopped receiving new data after October 2026. The exact cause was not confirmed. The collector needed both a working Oracle VM and valid Google Drive credentials, so either side could stop uploads.

## What we changed later

The old Google Drive collector code and its GitHub Actions workflow have been removed from the project. A new Oracle VM now collects the feed and prepares daily Parquet files for Hugging Face. See [Phase 4](04_Phase4_Oracle_Hugging_Face_2026-12-06.md) for the current setup.

The old Google Drive files were left untouched for manual download. The previous Oracle VM was terminated on 6 December 2026 after the replacement collector was verified. Its attached boot volume was selected for permanent deletion.
