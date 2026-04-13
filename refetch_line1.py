#!/usr/bin/env python3
"""
Re-fetch commute times for line 1 stations.
"""

import asyncio
import os
import aiohttp
import json
from pathlib import Path

AMAP_KEY = os.environ.get("AMAP_KEY", "")
if not AMAP_KEY:
    raise SystemExit("Set the AMAP_KEY environment variable. Get a free key at https://lbs.amap.com/")

DESTINATIONS = [
    {"name": "星芸中心", "address": "星芸中心"},
    {"name": "雅居乐广场", "address": "雅居乐广场"},
]

# Line 1 stations to re-fetch
LINE1_STATIONS = [
    '一大会址·黄陂南路', '上海体育馆', '上海南站', '上海火车站', '上海马戏城',
    '中山北路', '人民广场', '共富新村', '共康路', '友谊西路', '呼兰路',
    '外环路', '宝安公路', '富锦路', '常熟路', '延长路', '彭浦新村',
    '徐家汇', '新闸路', '汉中路', '汶水路', '漕宝路', '莘庄', '莲花路',
    '衡山路', '通河新村', '锦江乐园', '陕西南路'
]

# Load current station times from the JSON file
STATION_TIMES_FILE = Path("station_times_updated.json")
if STATION_TIMES_FILE.exists():
    STATION_COMMUTE_TIMES = json.loads(STATION_TIMES_FILE.read_text())
else:
    STATION_COMMUTE_TIMES = {}

CONCURRENCY = 4
semaphore = asyncio.Semaphore(CONCURRENCY)


async def amap_poi_search(session: aiohttp.ClientSession, keywords: str) -> dict | None:
    """Simple POI search."""
    url = f"https://restapi.amap.com/v3/place/text?key={AMAP_KEY}&keywords={keywords}&city=上海"
    try:
        async with session.get(url) as resp:
            data = await resp.json()
            if data.get("status") == "1" and data.get("pois"):
                poi = data["pois"][0]
                lng, lat = poi["location"].split(",")
                return {"lng": float(lng), "lat": float(lat)}
    except Exception:
        pass
    return None


async def get_commute_time(session: aiohttp.ClientSession, origin: dict, dest: dict) -> int:
    """Get transit commute time in minutes. Returns -1 on failure."""
    url = (
        f"https://restapi.amap.com/v3/direction/transit/integrated?"
        f"key={AMAP_KEY}&origin={origin['lng']},{origin['lat']}"
        f"&destination={dest['lng']},{dest['lat']}&city=上海"
    )
    try:
        async with session.get(url) as resp:
            data = await resp.json()
            if data.get("status") == "1" and data.get("route", {}).get("transits"):
                duration = int(data["route"]["transits"][0]["duration"])
                return round(duration / 60)
    except Exception:
        pass
    return -1


async def fetch_station_times(
    session: aiohttp.ClientSession,
    station_name: str,
    dest_coords: list[dict],
    max_retries: int = 5,
) -> tuple[str, list[int]]:
    """Fetch times for a station with retries."""
    async with semaphore:
        # Try different search patterns
        patterns = [f"{station_name}地铁站", f"{station_name}站", station_name]
        station_coords = None

        for pattern in patterns:
            station_coords = await amap_poi_search(session, pattern)
            if station_coords:
                break

        if not station_coords:
            print(f"  ✗ {station_name}: geocode failed")
            return station_name, [-1, -1]

        new_times = []
        for dest in dest_coords:
            for attempt in range(max_retries):
                time_mins = await get_commute_time(session, station_coords, dest)
                if time_mins != -1:
                    new_times.append(time_mins)
                    break
                else:
                    wait_time = 2 ** attempt
                    if attempt < max_retries - 1:
                        await asyncio.sleep(wait_time)
            else:
                new_times.append(-1)

        old_times = STATION_COMMUTE_TIMES.get(station_name, [-1, -1])
        status = "✓" if -1 not in new_times else "◐"
        print(f"  {status} {station_name}: {old_times} -> {new_times}")
        return station_name, new_times


async def main():
    print(f"Re-fetching {len(LINE1_STATIONS)} line 1 stations...")

    async with aiohttp.ClientSession() as session:
        # Get destination coordinates
        print("\nGeocoding destinations...")
        dest_coords = []
        for dest in DESTINATIONS:
            coords = await amap_poi_search(session, dest["address"])
            if coords:
                dest_coords.append(coords)
                print(f"  ✓ {dest['name']}: {coords}")
            else:
                print(f"  ✗ {dest['name']}: geocode failed")
                return

        # Fetch times concurrently
        print(f"\nFetching times (concurrency={CONCURRENCY})...")
        tasks = [
            fetch_station_times(session, name, dest_coords)
            for name in LINE1_STATIONS
        ]

        results = await asyncio.gather(*tasks)

    # Merge results
    updated = dict(STATION_COMMUTE_TIMES)
    for name, new_times in results:
        if -1 not in new_times:
            updated[name] = new_times

    # Count changes
    changed = sum(1 for name, times in results if updated.get(name) != STATION_COMMUTE_TIMES.get(name))
    still_missing = sum(1 for _, times in results if -1 in times)

    print(f"\nUpdated {changed} stations, {still_missing} still have missing data")

    # Save to file
    Path("station_times_updated.json").write_text(
        json.dumps(updated, ensure_ascii=False, indent=2)
    )
    print("Saved to station_times_updated.json")

    # Output JS constant
    output = json.dumps(updated, ensure_ascii=False, separators=(",", ":"))
    print(f"\n// Updated STATION_COMMUTE_TIMES:\nconst STATION_COMMUTE_TIMES = {output};")


if __name__ == "__main__":
    asyncio.run(main())
