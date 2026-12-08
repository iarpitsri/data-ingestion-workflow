import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

# Standard library only (zero pip install overhead in GitHub Actions)
PIPELINES = {
    "gbfs_status": {
        "url": "https://gbfs.citibikenyc.com/gbfs/en/station_status.json",
        "subdir": "gbfs_citibike/station_status",
        "prefix": "station_status",
    },
    "gbfs_info": {
        "url": "https://gbfs.citibikenyc.com/gbfs/en/station_information.json",
        "subdir": "gbfs_citibike/station_information",
        "prefix": "station_info",
    },
    "carbon_national": {
        "url": "https://api.carbonintensity.org.uk/intensity",
        "subdir": "uk_carbon/national",
        "prefix": "national",
    },
    "carbon_regional": {
        "url": "https://api.carbonintensity.org.uk/regional",
        "subdir": "uk_carbon/regional",
        "prefix": "regional",
    },
    "opensky_spain": {
        # 5x5 deg box = 25 sq deg -> 1 credit per anonymous request
        "url": "https://opensky-network.org/api/states/all?lamin=38.0&lomin=-6.0&lamax=43.0&lomax=-1.0",
        "subdir": "opensky/states",
        "prefix": "states_spain",
    },
}


def fetch_json_bytes(url: str, retries: int = 3, timeout: int = 30) -> bytes:
    headers = {"Accept": "application/json", "User-Agent": "MBDS-Ingestion-Collector/1.0"}
    for attempt in range(1, retries + 1):
        try:
            req = Request(url, headers=headers)
            with urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
            # Validate JSON before saving so corrupted responses never enter raw/
            json.loads(raw.decode("utf-8"))
            return raw
        except HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("X-Rate-Limit-Retry-After-Seconds", 30))
                print(f"[WARN] 429 rate-limited on {url}; skipping this cycle (retry-after={wait}s).")
                return b""
            print(f"[WARN] HTTP {e.code} on attempt {attempt}/{retries} for {url}")
        except (URLError, json.JSONDecodeError, TimeoutError) as e:
            print(f"[WARN] {type(e).__name__} on attempt {attempt}/{retries} for {url}: {e}")
        time.sleep(5 * attempt)
    return b""


def run_collection(sources: list[str], out_root: Path) -> None:
    now = datetime.now(timezone.utc)
    ts_str = now.strftime("%Y%m%d_%H%M%S")

    for name in sources:
        cfg = PIPELINES[name]
        payload = fetch_json_bytes(cfg["url"])
        if not payload:
            print(f"[SKIP] No valid data saved for {name}")
            continue

        # Matches HDFS raw/ naming convention: raw/<source>/<dataset>/YYYY/MM/DD/
        target_dir = (
            out_root
            / cfg["subdir"]
            / now.strftime("%Y")
            / now.strftime("%m")
            / now.strftime("%d")
        )
        target_dir.mkdir(parents=True, exist_ok=True)
        out_file = target_dir / f"{cfg['prefix']}_{ts_str}.json"
        out_file.write_bytes(payload)
        print(f"[OK] Saved {out_file} ({len(payload):,} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collect raw JSON snapshots for data ingestion.")
    parser.add_argument(
        "--sources",
        nargs="+",
        default=list(PIPELINES.keys()),
        choices=list(PIPELINES.keys()),
        help="Which source endpoints to fetch.",
    )
    parser.add_argument("--out", default="raw", help="Root output directory.")
    args = parser.parse_args()
    run_collection(args.sources, Path(args.out))
