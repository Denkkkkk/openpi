#!/usr/bin/env python3  
from __future__ import annotations

import argparse
import os
import pathlib
import sys
import time
from typing import Iterable

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
_SRC_PATH = _REPO_ROOT / "src"
if str(_SRC_PATH) not in sys.path:
    sys.path.insert(0, str(_SRC_PATH))

from openpi.shared import download


BASE_CHECKPOINTS = {
    # "pi0_base": "gs://openpi-assets/checkpoints/pi0_base",
    "pi0_fast_base": "gs://openpi-assets/checkpoints/pi0_fast_base",
    "pi05_base": "gs://openpi-assets/checkpoints/pi05_base",
}

FINE_TUNED_CHECKPOINTS = {
    # "pi0_fast_droid": "gs://openpi-assets/checkpoints/pi0_fast_droid",
    # "pi0_droid": "gs://openpi-assets/checkpoints/pi0_droid",
    # "pi0_aloha_towel": "gs://openpi-assets/checkpoints/pi0_aloha_towel",
    # "pi0_aloha_tupperware": "gs://openpi-assets/checkpoints/pi0_aloha_tupperware",
    # "pi0_aloha_pen_uncap": "gs://openpi-assets/checkpoints/pi0_aloha_pen_uncap",
    "pi05_libero": "gs://openpi-assets/checkpoints/pi05_libero",
    # "pi05_droid": "gs://openpi-assets/checkpoints/pi05_droid",
}


def _repo_root() -> pathlib.Path:
    return _REPO_ROOT


def _select_checkpoints(subset: str) -> dict[str, str]:
    if subset == "base":
        return dict(BASE_CHECKPOINTS)
    if subset == "finetuned":
        return dict(FINE_TUNED_CHECKPOINTS)
    if subset == "all":
        return {**BASE_CHECKPOINTS, **FINE_TUNED_CHECKPOINTS}
    raise ValueError(f"Unknown subset: {subset}")


def _download_all(
    items: dict[str, str],
    *,
    force: bool,
    max_retries: int,
    retry_wait: float,
    download_kwargs: dict[str, object],
) -> list[pathlib.Path]:
    downloaded: list[pathlib.Path] = []
    if not items:
        print("No checkpoints selected. Update the checkpoint lists or choose another subset.")
        return downloaded
    for name, url in items.items():
        print(f"Downloading {name} -> {url}")
        attempt = 0
        while True:
            try:
                local_path = download.maybe_download(url, force_download=force, **download_kwargs)
                print(f"Saved to: {local_path}")
                downloaded.append(local_path)
                break
            except Exception as exc:  # noqa: BLE001 - surface the last error after retries
                attempt += 1
                if attempt > max_retries:
                    raise
                print(f"Download failed ({attempt}/{max_retries}). Retrying in {retry_wait:.1f}s...\n{exc}")
                time.sleep(retry_wait)
    return downloaded


def _ensure_dir(path: pathlib.Path) -> pathlib.Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def _print_summary(paths: Iterable[pathlib.Path]) -> None:
    print("\nDownload complete. Local paths:")
    for path in paths:
        print(f"- {path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download all openpi pretrained checkpoints into a local checkpoints folder.")
    parser.add_argument(
        "--subset",
        choices=["all", "base", "finetuned"],
        default="all",
        help="Which checkpoints to download (default: all).",
    )
    parser.add_argument(
        "--output-dir",
        default=str(_repo_root() / "checkpoints"),
        help="Local checkpoints directory (default: <repo>/checkpoints).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download even if cached locally.",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="Max retry attempts for flaky network (default: 3).",
    )
    parser.add_argument(
        "--retry-wait",
        type=float,
        default=5.0,
        help="Seconds to wait between retries (default: 5.0).",
    )
    parser.add_argument(
        "--gcs-token",
        default=None,
        help="GCS token for gcsfs (use 'anon' for public access).",
    )

    args = parser.parse_args()
    output_dir = _ensure_dir(pathlib.Path(args.output_dir).expanduser().resolve())

    os.environ["OPENPI_DATA_HOME"] = str(output_dir)

    checkpoints = _select_checkpoints(args.subset)
    download_kwargs: dict[str, object] = {}
    if args.gcs_token:
        download_kwargs["token"] = args.gcs_token
    paths = _download_all(
        checkpoints,
        force=args.force,
        max_retries=args.max_retries,
        retry_wait=args.retry_wait,
        download_kwargs=download_kwargs,
    )
    _print_summary(paths)


if __name__ == "__main__":
    main()
