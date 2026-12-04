# Raw Data Snapshots (Ingestion Layer)

Automated raw JSON snapshots collected in UTC using the exact folder/file naming used by our OSBDET Apache NiFi flows.

## Directory Layout
- `raw/gbfs_citibike/station_status/dt=YYYY-MM-DD/` — Live bike/dock availability per station
- `raw/gbfs_citibike/station_information/dt=YYYY-MM-DD/` — Static station metadata (name, lat/lon, capacity) for joins
- `raw/uk_carbon/national/dt=YYYY-MM-DD/` — UK actual vs. forecast carbon intensity (30-min slots)
- `raw/uk_carbon/regional/dt=YYYY-MM-DD/` — 17 UK regions + generation fuel mix (wind, solar, gas, etc.)
- `raw/opensky/states/dt=YYYY-MM-DD/` — Live aircraft state vectors over Central Spain (positional JSON arrays)

## Quick Start for Teammates
- **Inspect schemas:** Click any `.json` file above or click **Code → Download ZIP**.
- **Load into OSBDET:** Run `git clone <repo-url>` inside OSBDET, then ingest into HDFS via NiFi (`ListFile → FetchFile → PutHDFS`) or run the attached live NiFi `InvokeHTTP` JSON flows.
