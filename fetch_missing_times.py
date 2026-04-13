#!/usr/bin/env python3
"""
Fetch missing commute times for metro stations with -1 values.
Uses concurrent requests with exponential backoff for failures.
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

# Updated station data after first run
STATION_COMMUTE_TIMES = {"隆昌路":[37,42],"水产路":[65,65],"江月路":[64,60],"书院":[99,93],"桂林路":[57,50],"莲溪路":[60,56],"联航路":[54,49],"爱国路":[39,-1],"周浦":[61,55],"潘广路":[71,78],"红宝石路":[45,38],"临港大道":[105,-1],"复旦大学":[-1,-1],"康恒路":[-1,-1],"下沙":[-1,-1],"花木路":[45,40],"四平路":[28,-1],"华夏西路":[-1,-1],"鹤涛路":[-1,-1],"马当路":[-1,-1],"呼兰路":[-1,-1],"沈梅路":[-1,-1],"西岑":[-1,-1],"芳甸路":[-1,-1],"周浦东":[-1,61],"莲花路":[58,-1],"国家会展中心":[71,-1],"蓝天路":[67,-1],"繁荣路":[75,-1],"一大会址·新天地":[-1,-1],"外环路":[-1,-1],"大柏树":[36,37],"蟠龙路":[58,-1],"锦江乐园":[44,34],"康桥":[58,52],"台儿庄路":[-1,-1],"剑川路":[-1,-1],"徐盈路":[-1,-1],"徐泾北城":[-1,66],"东川路":[86,76],"虹口足球场":[-1,34],"金桥":[-1,-1],"鹤沙航城":[-1,-1],"金平路":[-1,-1],"杨高中路":[43,-1],"祁华路":[-1,83],"老西门":[-1,-1],"顾唐路":[-1,-1],"华宁路":[-1,-1],"嘉松中路":[-1,-1],"漕河泾开发区":[-1,-1],"民雷路":[-1,-1],"龙耀路":[-1,-1],"上大路":[-1,-1],"闵行开发区":[-1,-1],"曹路":[-1,-1],"罗山路":[50,45],"北蔡":[-1,-1],"乐秀路":[-1,-1],"赵巷":[-1,-1],"下南路":[-1,-1],"大连路":[-1,-1],"赤峰路":[48,-1],"大场镇":[-1,-1],"复兴岛":[-1,47],"人民广场":[25,-1],"华鹏路":[54,-1],"北新泾":[-1,-1],"世博大道":[32,35],"浦东1号2号航站楼":[77,72],"东明路":[42,40],"文井路":[85,75],"朱梅路":[-1,47],"汇金路":[75,68],"富锦路":[54,44],"陆家浜路":[26,21],"世博会博物馆":[29,32],"上海马戏城":[31,33],"东陆路":[35,41],"上海体育馆":[40,29],"蓝村路":[39,39],"东宝兴路":[20,32],"世纪大道":[34,20],"春申路":[-1,51],"景洪路":[75,61],"上海火车站":[27,22],"宝山路":[23,30],"银都路":[63,53],"上海科技馆":[39,34],"新村路":[53,47],"中潭路":[30,27],"云山路":[43,40],"淞虹路":[43,32],"世纪公园":[32,26],"西藏南路":[28,23],"颛桥":[67,57],"鲁班路":[38,31],"北桥":[70,60],"沈杜公路":[56,51],"浦三路":[-1,50],"一大会址·黄陂南路":[37,-1],"嘉怡路":[54,45],"川沙":[57,51],"望园路":[112,89],"高青路":[47,42],"唐镇":[71,65],"张华浜":[61,52],"浦东南路":[29,29],"国权路":[23,33],"威宁路":[38,27],"环城东路":[96,86],"华夏东路":[52,46],"塘桥":[39,32],"徐家汇":[37,36],"长寿路":[29,25],"金粤路":[54,49],"南京东路":[14,16],"奉浦大道":[93,98],"广兰路":[42,36],"新闸路":[31,12],"远东大道":[65,59],"景西路":[68,53],"海天三路":[72,66],"奉贤新城":[-1,-1],"昌平路":[45,38],"张江高科":[48,-1],"平凉路":[32,37],"龙柏新村":[46,51],"汉中路":[24,13],"中山公园":[36,26],"江宁路":[27,23],"衡山路":[32,22],"肇嘉浜路":[36,32],"淮海中路":[28,25],"祁安路":[61,53],"虹桥2号航站楼":[-1,41],"巨峰路":[47,46],"杨高北路":[40,46],"自然博物馆":[25,23],"金海路":[58,46],"上海汽车城":[81,73],"丰翔路":[77,57],"武宁路":[31,27],"虹桥火车站":[48,41],"东安路":[36,31],"通河新村":[-1,32],"南大路":[63,55],"江苏路":[46,24],"金京路":[54,60],"上海赛车场":[73,65],"延安西路":[39,30],"静安寺":[26,15],"后滩":[41,47],"淞发路":[48,64],"金科路":[50,33],"博兴路":[54,41],"虹桥路":[36,50],"美兰湖":[77,71],"漕溪路":[42,41],"凌空路":[60,54],"向城路":[35,28],"长江南路":[43,46],"石龙路":[45,40],"龙阳路":[35,30],"长清路":[35,38],"顾村公园":[65,59],"张江路":[62,56],"高桥":[43,53],"淞滨路":[53,-1],"德平路":[39,47],"大世界":[32,17],"锦绣路":[-1,-1],"永德路":[-1,76],"临洮路":[-1,-1],"高桥西":[-1,-1],"友谊路":[72,72],"紫藤路":[-1,-1],"学林路":[-1,-1],"五莲路":[-1,-1],"娄山关路":[-1,-1],"申江路":[44,50],"双江路":[38,48],"嘉定西":[76,68],"陆家嘴":[22,16],"安亭":[83,75],"国帆路":[34,55],"中科路":[57,59],"泗泾":[69,75],"东靖路":[56,48],"港城路":[-1,55],"洞泾":[-1,-1],"航中路":[-1,69],"白银路":[-1,-1],"五洲大道":[-1,-1],"嘉定北":[-1,-1],"松江大学城":[-1,-1],"曹杨路":[-1,-1],"上海儿童医学中心":[38,32],"洲海路":[51,52],"共康路":[39,29],"昌吉东路":[78,70],"基隆路":[47,57],"三林东":[52,47],"航津路":[67,72],"中华艺术宫":[40,36],"中山北路":[38,17],"武定路":[35,26],"创新中路":[49,58],"浦电路":[44,-1],"外高桥保税区南":[-1,-1],"源深体育中心":[-1,-1],"芳华路":[-1,-1],"龙漕路":[-1,-1],"外高桥保税区北":[-1,-1],"殷高路":[-1,-1],"松江新城":[-1,-1],"丹阳路":[-1,-1],"上海西站":[-1,-1],"紫竹高新区":[-1,-1],"同济大学":[-1,-1],"航头东":[62,57],"华夏中路":[46,41],"新江湾城":[32,42],"松江体育中心":[87,90],"龙华":[47,48],"迪士尼":[94,58],"古浪路":[59,51],"罗秀路":[60,45],"龙居路":[54,54],"惠南":[86,72],"南陈路":[57,51],"野生动物园":[72,67],"通南路":[42,50],"行知路":[48,42],"长江西路":[44,48],"合川路":[50,45],"龙华中路":[34,35],"蟠祥路・国家会计学院":[56,46],"源深路":[33,33],"镇坪路":[32,29],"双柏路":[72,57],"中宁路":[41,32],"曲阜路":[-1,22],"浦东大道":[42,29],"大木桥路":[40,33],"星中路":[53,67],"曙建路":[83,56],"朱家角":[91,92],"佘山":[96,91],"爱辉路":[62,43],"七宝":[-1,-1],"嘉善路":[-1,-1],"枫桥路":[-1,-1],"东方绿舟":[-1,-1],"光明路":[-1,-1],"常熟路":[-1,-1],"江川路":[-1,-1],"浦东足球场":[52,47],"青浦新城":[78,71],"花桥":[95,94],"耀华路":[-1,39],"云台路":[-1,-1],"市光路":[-1,-1],"民生路":[47,39],"嘉定新城":[78,69],"金海湖":[-1,104],"打浦桥":[33,33],"漕盈路":[81,74],"嫩江路":[40,44],"李子园":[47,39],"杨高南路":[45,40],"芳芯路":[47,41],"临沂新村":[40,35],"铜川路":[45,36],"豫园":[16,22],"翔殷路":[38,54],"罗南新村":[75,79],"岚皋路":[42,36],"黄兴公园":[36,40],"北中路":[49,43],"隆德路":[44,28],"宜山路":[39,35],"惠南东":[82,77],"殷高西路":[42,43],"上海动物园":[50,54],"延吉中路":[-1,38],"江湾镇":[-1,-1],"三门路":[-1,-1],"马陆":[-1,-1],"江浦公园":[-1,-1],"凌兆新村":[43,38],"南翔":[58,50],"康新公路":[68,54],"新场":[65,60],"东方体育中心":[39,34],"秀沿路":[65,49],"小南门":[35,-1],"祁连山路":[50,42],"淀山湖大道":[85,78],"商城路":[-1,-1],"滴水湖":[-1,-1],"迎春路":[-1,-1],"真如":[-1,-1],"殷高东路":[-1,-1],"三林":[-1,-1],"金桥路":[-1,-1],"灵岩南路":[-1,-1],"抚顺路":[-1,-1],"天潼路":[17,23],"黄兴路":[42,-1],"吴中路":[-1,-1],"上海体育场":[-1,-1],"上海游泳馆":[-1,30],"北洋泾路":[37,32],"江浦路":[40,33],"姚虹路":[49,41],"宁国路":[25,31],"桃浦新村":[55,47],"陈翔公路":[69,53],"宝安公路":[50,-1],"四川北路":[11,23],"武威路":[-1,44],"共富新村":[47,37],"定边路":[52,43],"鞍山新村":[27,31],"友谊西路":[52,42],"海伦路":[16,25],"上海财经大学":[36,47],"南京西路":[23,12],"国际客运中心":[17,23],"云锦路":[40,51],"邮电新村":[18,27],"兆丰路":[85,77],"提篮桥":[19,25],"御桥":[63,49],"莘庄":[51,41],"宋园路":[32,36],"曲阳路":[24,27],"元江路":[75,60],"长风公园":[51,47],"伊犁路":[34,38],"大渡河路":[40,36],"南浦大桥":[35,30],"陈春路":[49,49],"五角场":[25,35],"江湾体育场":[27,37],"昌邑路":[36,35],"上南路":[50,57],"九亭":[62,57],"水城路":[-1,53],"武威东路":[57,49],"龙溪路":[38,42],"虹梅南路":[66,51],"西藏北路":[25,22],"梅岭北路":[59,42],"萧塘":[89,79],"桂林公园":[42,43],"杨思":[37,32],"临平路":[25,35],"虹漕路":[-1,-1],"彭浦新村":[-1,-1],"杨树浦路":[31,36],"虹梅路":[57,57],"江杨北路":[-1,-1],"醉白池":[-1,-1],"芦恒路":[-1,-1],"中兴路":[-1,23],"铁力路":[63,64],"上海松江站":[94,89],"东兰路":[-1,-1],"黄杨路":[58,-1],"汶水路":[-1,-1],"虹桥1号航站楼":[-1,-1],"高科西路":[42,37],"真光路":[47,38],"丰庄":[48,44],"浦江镇":[50,45],"华东理工大学":[57,42],"宝杨路":[58,59],"真北路":[43,39],"大华三路":[46,40],"上海图书馆":[25,29],"中春路":[65,58],"祁连山南路":[45,41],"歇浦路":[38,38],"东昌路":[26,21],"锦秋路":[67,59],"顾戴路":[61,52],"交通大学":[27,39],"金沙江西路":[61,48],"延长路":[29,32],"虹莘路":[70,71],"西渡":[86,76],"云顺路":[50,45],"上海南站":[41,31],"金沙江路":[37,30],"真新新村":[50,41],"刘行":[68,62],"漕宝路":[40,32],"金运路":[54,50],"场中路":[52,46],"陕西南路":[23,23],"上海大学":[59,53],"成山路":[35,42],"七莘路":[56,72]}

# Concurrency control
CONCURRENCY = 8
semaphore = asyncio.Semaphore(CONCURRENCY)


async def amap_poi_search(session: aiohttp.ClientSession, keywords: str) -> dict | None:
    """Simple POI search - same as index.html's amapGeocode."""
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


async def get_commute_time(
    session: aiohttp.ClientSession,
    origin: dict,
    dest: dict,
) -> int:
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


async def fetch_station_times_with_backoff(
    session: aiohttp.ClientSession,
    station_name: str,
    dest_coords: list[dict],
    current_times: list[int],
    max_retries: int = 5,
) -> tuple[str, list[int]]:
    """
    Fetch missing times for a station with exponential backoff.
    Only fetches times that are currently -1.
    """
    async with semaphore:
        # Simple search: "<station_name>地铁站"
        station_coords = await amap_poi_search(session, f"{station_name}地铁站")
        if not station_coords:
            print(f"  ✗ {station_name}: geocode failed")
            return station_name, current_times

        new_times = list(current_times)

        for i, dest in enumerate(dest_coords):
            if current_times[i] != -1:
                continue  # Skip if already have data

            # Exponential backoff for this destination
            for attempt in range(max_retries):
                time_mins = await get_commute_time(session, station_coords, dest)
                if time_mins != -1:
                    new_times[i] = time_mins
                    break
                else:
                    # Exponential backoff: 1s, 2s, 4s, 8s, 16s
                    wait_time = 2 ** attempt
                    if attempt < max_retries - 1:
                        await asyncio.sleep(wait_time)

        status = "✓" if -1 not in new_times else "◐" if new_times != current_times else "✗"
        print(f"  {status} {station_name}: {current_times} -> {new_times}")
        return station_name, new_times


async def main():
    # Find stations with missing data
    missing_stations = {
        name: times
        for name, times in STATION_COMMUTE_TIMES.items()
        if -1 in times
    }

    print(f"Found {len(missing_stations)} stations with missing data")

    if not missing_stations:
        print("No missing data to fetch!")
        return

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

        # Fetch missing times concurrently
        print(f"\nFetching missing times (concurrency={CONCURRENCY})...")
        tasks = [
            fetch_station_times_with_backoff(
                session, name, dest_coords, times
            )
            for name, times in missing_stations.items()
        ]

        results = await asyncio.gather(*tasks)

    # Merge results with existing data
    updated = dict(STATION_COMMUTE_TIMES)
    updated_count = 0
    still_missing = 0

    for name, new_times in results:
        old_times = updated[name]
        if new_times != old_times:
            updated[name] = new_times
            updated_count += 1
        if -1 in new_times:
            still_missing += 1

    print(f"\nUpdated {updated_count} stations, {still_missing} still have missing data")

    # Output as JSON for easy copy-paste
    output = json.dumps(updated, ensure_ascii=False, separators=(",", ":"))
    print(f"\n// Updated STATION_COMMUTE_TIMES:\nconst STATION_COMMUTE_TIMES = {output};")

    # Also save to file
    Path("station_times_updated.json").write_text(
        json.dumps(updated, ensure_ascii=False, indent=2)
    )
    print("\nSaved to station_times_updated.json")


if __name__ == "__main__":
    asyncio.run(main())
