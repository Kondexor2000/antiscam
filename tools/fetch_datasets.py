"""Download public AntiScam datasets as local CSV files.

Run with: python tools/fetch_datasets.py [--include-12-sources]
Requires: pip install -e ".[datasets]"
"""

from __future__ import annotations

import io
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd
from ucimlrepo import fetch_ucirepo


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

TABULAR_DATASETS = {
    327: "uci_phishing_websites.csv",
    967: "uci_phiusiil_phishing_url.csv",
}
SMS_ARCHIVE_URL = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"
ZENODO_RECORD_URL = "https://zenodo.org/api/records/{record_id}"
EXTERNAL_DATA_DIR = DATA_DIR / "external"

# These files are separate public corpora distributed in the CC BY 4.0
# Zenodo record 8339691. Their histories and collection methods differ; keep
# them as separate CSVs and do not concatenate them for analysis.
EMAIL_CORPORA = {
    "Nigerian_5.csv": "nigerian_5.csv",
    "Enron.csv": "enron.csv",
    "SpamAssasin.csv": "spamassassin.csv",
    "TREC_07.csv": "trec_07.csv",
    "TREC_05.csv": "trec_05.csv",
    "CEAS_08.csv": "ceas_08.csv",
    "Nazario.csv": "nazario.csv",
    "Ling.csv": "ling.csv",
    "Nazario_5.csv": "nazario_5.csv",
    "TREC_06.csv": "trec_06.csv",
    "Nigerian_Fraud.csv": "nigerian_fraud.csv",
}
URL_DATASET_RECORD_ID = "19371661"
URL_DATASET_FILE = "balanced_urls.csv"


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Download the project's public datasets.")
    parser.add_argument(
        "--include-12-sources",
        action="store_true",
        help="Also download 11 email corpora and one phishing URL dataset (several hundred MB).",
    )
    parser.add_argument(
        "--only-12-sources",
        action="store_true",
        help="Download only the 12 additional sources; skip the UCI datasets.",
    )
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if args.only_12_sources:
        fetch_12_sources()
        return

    # UCI currently serves this classic corpus as a ZIP; retain its original
    # labels and message text while converting the tab-separated file to CSV.
    with urllib.request.urlopen(SMS_ARCHIVE_URL, timeout=60) as response:
        archive_bytes = response.read()
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        sms = pd.read_csv(
            archive.open("SMSSpamCollection"),
            sep="\t",
            header=None,
            names=["label", "text"],
            encoding="utf-8",
        )
    sms_path = DATA_DIR / "uci_sms_spam_collection.csv"
    sms.to_csv(sms_path, index=False)
    print(f"Saved {len(sms):,} rows to {sms_path.relative_to(ROOT)}")

    for dataset_id, filename in TABULAR_DATASETS.items():
        dataset = fetch_ucirepo(id=dataset_id)
        features = dataset.data.features
        targets = dataset.data.targets
        if targets is None or targets.empty:
            raise RuntimeError(f"UCI dataset {dataset_id} does not provide target labels.")

        frame = pd.concat([features, targets], axis=1)
        destination = DATA_DIR / filename
        frame.to_csv(destination, index=False)
        print(f"Saved {len(frame):,} rows to {destination.relative_to(ROOT)}")

    if args.include_12_sources:
        fetch_12_sources()


def fetch_12_sources() -> None:
    EXTERNAL_DATA_DIR.mkdir(parents=True, exist_ok=True)
    download_zenodo_files("8339691", EMAIL_CORPORA)
    download_zenodo_files(
        URL_DATASET_RECORD_ID,
        {URL_DATASET_FILE: "edgephish_balanced_urls.csv"},
    )


def download_zenodo_files(record_id: str, selected_files: dict[str, str]) -> None:
    """Download selected files from a public Zenodo record into data/external."""
    request = urllib.request.Request(
        ZENODO_RECORD_URL.format(record_id=record_id),
        headers={"User-Agent": "AntiScam-public-data-fetcher/1.0"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        record = json.load(response)

    available = {item["key"]: item for item in record.get("files", [])}
    missing = sorted(set(selected_files) - set(available))
    if missing:
        raise RuntimeError(
            f"Zenodo record {record_id} no longer contains expected files: {missing}"
        )

    for source_name, destination_name in selected_files.items():
        destination = EXTERNAL_DATA_DIR / destination_name
        if destination.exists():
            print(f"Already present: {destination.relative_to(ROOT)}")
            continue

        download_url = available[source_name]["links"].get("download") or available[source_name]["links"]["self"]
        request = urllib.request.Request(
            download_url,
            headers={"User-Agent": "AntiScam-public-data-fetcher/1.0"},
        )
        with urllib.request.urlopen(request, timeout=180) as response:
            temporary_path = destination.with_suffix(destination.suffix + ".part")
            with temporary_path.open("wb") as output:
                shutil.copyfileobj(response, output)
        expected_size = available[source_name].get("size")
        if expected_size is not None and temporary_path.stat().st_size != expected_size:
            temporary_path.unlink(missing_ok=True)
            raise RuntimeError(f"Downloaded file size does not match Zenodo metadata: {source_name}")
        temporary_path.replace(destination)
        print(f"Downloaded {source_name} to {destination.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
