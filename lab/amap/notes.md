# 高德地图 API 使用笔记

公共交通路线规划 API 的使用经验总结。

## 概览

| 项目 | 信息 |
|------|------|
| 官网 | https://lbs.amap.com/ |
| 服务类型 | Web 服务 API (HTTP) |
| 返回格式 | JSON |
| 免费配额 | 个人开发者约 5000 次/日/接口 |
| 商用定价 | 约 30 元/万次 |

---

## 申请流程

1. 注册 [高德开放平台](https://lbs.amap.com/) 账号
2. 进入控制台 → 应用管理 → 创建新应用
3. 添加 Key，服务平台选择 **Web服务**
4. 获得 API Key

---

## 核心 API

### 1. 地理编码（地址 → 坐标）

**端点：**
```
GET https://restapi.amap.com/v3/geocode/geo
```

**参数：**
| 参数 | 必填 | 说明 |
|------|------|------|
| `key` | 是 | API Key |
| `address` | 是 | 地址字符串 |
| `city` | 否 | 城市名，提高精度 |

**示例请求：**
```
https://restapi.amap.com/v3/geocode/geo?key=YOUR_KEY&address=人民广场地铁站&city=上海
```

**返回：**
```json
{
  "status": "1",
  "geocodes": [
    {
      "formatted_address": "上海市黄浦区人民广场地铁站",
      "location": "121.475108,31.232687"
    }
  ]
}
```

`location` 格式：`经度,纬度`

---

### 2. 公交路线规划（坐标 → 路线）

**端点：**
```
GET https://restapi.amap.com/v3/direction/transit/integrated
```

**参数：**
| 参数 | 必填 | 说明 |
|------|------|------|
| `key` | 是 | API Key |
| `origin` | 是 | 起点坐标 `lng,lat` |
| `destination` | 是 | 终点坐标 `lng,lat` |
| `city` | 是 | 城市名或编码 |

**示例请求：**
```
https://restapi.amap.com/v3/direction/transit/integrated?key=YOUR_KEY&origin=121.475108,31.232687&destination=121.448642,31.306604&city=上海
```

**返回结构：**
```json
{
  "status": "1",
  "route": {
    "origin": "121.475108,31.232687",
    "destination": "121.448642,31.306604",
    "transits": [
      {
        "cost": "4.0",
        "duration": "1230",
        "distance": "9570",
        "walking_distance": "0",
        "segments": [...]
      }
    ]
  }
}
```

---

## 返回数据详解

### transit 对象（每个方案）

| 字段 | 类型 | 说明 |
|------|------|------|
| `duration` | string | 预计耗时（秒） |
| `distance` | string | 总距离（米） |
| `walking_distance` | string | 步行距离（米） |
| `cost` | string | 票价（元） |
| `segments` | array | 分段详情 |

### segment 对象（每一段）

包含 `walking`（步行段）和 `bus`（公交/地铁段）。

### busline 对象（公交/地铁线路）

| 字段 | 类型 | 说明 |
|------|------|------|
| `name` | string | 线路名，如 "地铁1号线(莘庄--富锦路)" |
| `type` | string | 类型，如 "地铁线路" |
| `departure_stop` | object | 上车站 `{name, location}` |
| `arrival_stop` | object | 下车站 `{name, location}` |
| `via_stops` | array | 途经站点列表 |
| `via_num` | string | 途经站点数 |
| `polyline` | string | 路线坐标点 |
| `duration` | string | 本段耗时（秒） |
| `distance` | string | 本段距离（米） |

### polyline 格式

```
lng1,lat1;lng2,lat2;lng3,lat3;...
```

用分号分隔的坐标点序列，可直接用于地图绑定。

---

## Python 代码示例

```python
import requests

AMAP_KEY = "your_api_key"

def geocode(address: str, city: str = "上海") -> tuple[float, float]:
    """地址 → 经纬度"""
    url = "https://restapi.amap.com/v3/geocode/geo"
    params = {"key": AMAP_KEY, "address": address, "city": city}

    resp = requests.get(url, params=params)
    data = resp.json()

    if data["status"] != "1" or not data["geocodes"]:
        raise Exception(f"Geocode failed: {address}")

    location = data["geocodes"][0]["location"]
    lng, lat = location.split(",")
    return (float(lng), float(lat))


def get_transit_route(
    origin: tuple[float, float],
    destination: tuple[float, float],
    city: str = "上海"
) -> dict:
    """获取公交路线"""
    url = "https://restapi.amap.com/v3/direction/transit/integrated"
    params = {
        "key": AMAP_KEY,
        "origin": f"{origin[0]},{origin[1]}",
        "destination": f"{destination[0]},{destination[1]}",
        "city": city,
    }

    resp = requests.get(url, params=params)
    data = resp.json()

    if data["status"] != "1":
        raise Exception(f"API error: {data}")

    return data["route"]


def parse_polyline(polyline: str) -> list[tuple[float, float]]:
    """polyline 字符串 → 坐标列表"""
    points = []
    for point in polyline.split(";"):
        lng, lat = point.split(",")
        points.append((float(lng), float(lat)))
    return points


# 使用示例
origin = geocode("人民广场地铁站")
destination = geocode("彭浦新村地铁站")
route = get_transit_route(origin, destination)

# 第一个方案
transit = route["transits"][0]
print(f"耗时: {int(transit['duration']) // 60} 分钟")
print(f"票价: {transit['cost']} 元")

# 获取路线坐标用于地图绑定
for segment in transit["segments"]:
    buslines = segment.get("bus", {}).get("buslines", [])
    for line in buslines:
        points = parse_polyline(line["polyline"])
        print(f"线路 {line['name']}: {len(points)} 个坐标点")
```

---

## 实测结果

**人民广场 → 彭浦新村：**

| 项目 | 数据 |
|------|------|
| 预计时间 | 20 分钟 |
| 总距离 | 9.6 公里 |
| 票价 | 4 元 |
| 线路 | 地铁1号线（直达） |
| 途经站 | 新闸路、汉中路、上海火车站、中山北路、延长路、上海马戏城、汶水路 |

---

## 地图可视化

polyline 坐标可用于：

| 工具 | 用法 |
|------|------|
| Leaflet | `L.polyline(points).addTo(map)` |
| 高德 JS API | `new AMap.Polyline({path: points})` |
| Folium | `folium.PolyLine(locations=points)` |
| GeoJSON | 转为 `LineString` 类型 |

---

## 注意事项

1. **坐标顺序**：高德使用 `经度,纬度`（lng,lat），与某些库的 `lat,lng` 相反
2. **配额消耗**：完整查询需要 2 次地理编码 + 1 次路线规划 = 3 次调用
3. **城市参数**：公交路线规划必须指定城市
4. **多方案**：API 返回多个方案，按推荐顺序排列
5. **换乘场景**：如需换乘，`segments` 会有多段，每段可能有步行 + 公交
