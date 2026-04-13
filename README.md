# home-mapper

A Shanghai house-hunting map. Drop addresses on a map of every metro station in the city and instantly see how long the commute would be — by transit — to two fixed work destinations.

Built because spreadsheet-driven house hunting was tedious: every candidate address needed manual lookups in Amap or Google Maps, then transcribing two transit times into a sheet. This tool collapses that into "type address → see two numbers on a marker."

## What it does

- Renders every Shanghai Metro station from cached OSM data (~400 stations, no network needed once cached)
- Each station marker shows two pre-computed commute times to your work destinations, color-coded
- Type any address → geocoded via Amap → marker added with live transit calculation to both destinations
- Coordinates handled correctly for China: Amap returns GCJ-02, Leaflet/OSM expects WGS-84 — converted with `eviltransform`

## Stack

- **Frontend**: Single `index.html` — Leaflet.js, CartoDB Positron tiles, no build step
- **Backend**: Python script that batch-fills missing commute times via Amap's transit API (async with semaphore-based concurrency)
- **Data**: `metro-data.json` (cached OSM Overpass export of the metro network)

## Setup

You'll need a free [Amap (高德地图) Web Service key](https://lbs.amap.com/). Free tier gives ~5000 calls/day per endpoint.

### Frontend

1. Open `index.html` and replace `YOUR_AMAP_KEY` (line ~457) with your key
2. Update the `DESTINATIONS` constant (around line 459) with your own work locations
3. Open `index.html` directly in a browser — no server needed

### Updating commute times

If you change destinations, regenerate the cached times:

```bash
uv venv
uv pip install aiohttp
export AMAP_KEY=your_amap_key_here
python fetch_missing_times.py
```

This rewrites `station_times_updated.json`. The script also prints a JS-formatted constant you can paste into `index.html`'s `STATION_COMMUTE_TIMES` constant.

`refetch_line1.py` is the same idea but scoped to a single line — handy when transit data goes stale on one route.

## Architecture notes

- **Coordinate systems**: China uses GCJ-02 (encrypted). The flow is: Amap returns GCJ-02 → convert to WGS-84 with `eviltransform` → render on Leaflet (which expects WGS-84). OSM data is already WGS-84.
- **Why pre-compute commute times?** The Amap free tier caps requests, and computing 400 stations × 2 destinations on every page load wouldn't scale. Pre-computed values live in `STATION_COMMUTE_TIMES` inside `index.html` and are refreshed offline.
- **Why both `index.html` constant AND `station_times_updated.json`?** The JSON file is the source of truth maintained by the Python script; the JS constant is what the browser actually reads. Sync them by running `fetch_missing_times.py` and copying its output.

## License

MIT — see [LICENSE](LICENSE).
