# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Home Mapper is a Shanghai housing search web app that displays metro stations and custom house locations on an interactive map, with real-time commute time calculations to two work destinations (Star Yun Center and Yasali Plaza).

## Running the Application

**Frontend**: Open `index.html` directly in a browser. No build step required.
- Works offline for metro visualization (data cached in `metro-data.json`)
- Requires internet for geocoding and route planning (Amap API)

**Update commute times** (Python):
```bash
python fetch_missing_times.py
```
This updates `station_times_updated.json` and outputs a JavaScript constant for pasting into `index.html`.

## Architecture

### Frontend (`index.html`)
Single-file web app using:
- **Leaflet.js** for mapping with CartoDB Positron tiles
- **eviltransform** for GCJ-02 → WGS-84 coordinate conversion (required for China)
- **Amap Web Service API** for geocoding and transit route planning

Key data flow:
1. Metro stations rendered from cached `metro-data.json` (Overpass API export)
2. User inputs address → Amap geocoding → coordinates
3. Coordinates → Amap transit planning → commute times
4. GCJ-02 coords converted to WGS-84 for Leaflet display

### Data Files
- `metro-data.json`: Complete Shanghai Metro network (OSM data, ~1.6MB)
- `station_times_updated.json`: Pre-computed commute times for metro stations
- `STATION_COMMUTE_TIMES` constant in `index.html`: Active commute time data

### Python Script (`fetch_missing_times.py`)
Async script to fill missing commute times (-1 values):
- Uses `aiohttp` with semaphore-based concurrency (8 parallel requests)
- Multiple geocoding strategies per station
- Exponential backoff on failures

## Amap API Notes

See `lab/amap/notes.md` for detailed API documentation.

Key points:
- Coordinates are `lng,lat` format (not `lat,lng`)
- Transit planning requires city parameter
- Free quota: ~5000 calls/day/endpoint
- API key is embedded in `index.html`

## Coordinate Systems

China uses GCJ-02 (encrypted coordinates). This project:
- Receives GCJ-02 from Amap API
- Converts to WGS-84 using eviltransform for Leaflet/OSM display
- Metro data from OSM is already WGS-84
