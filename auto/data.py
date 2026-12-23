"""Weather, tides, markets, gas and map locations from open services. Each part may fail alone."""
import csv, datetime as dt, html, io, json, re, urllib.parse
from util import NOW, TZ, UA, get, get_json, when

WMO = {0: ("☀️", "天晴"), 1: ("🌤️", "大致天晴"), 2: ("⛅", "間中多雲"), 3: ("☁️", "多雲"), 45: ("🌫️", "有霧"), 48: ("🌫️", "霧凇"),
       51: ("🌦️", "微雨"), 53: ("🌦️", "毛毛雨"), 55: ("🌧️", "密毛毛雨"), 56: ("🌧️", "凍毛毛雨"), 57: ("🌧️", "凍毛毛雨"), 61: ("🌦️", "細雨"), 63: ("🌧️", "有雨"), 65: ("🌧️", "大雨"),
       66: ("🌧️", "凍雨"), 67: ("🌧️", "凍雨"), 71: ("🌨️", "細雪"), 73: ("🌨️", "有雪"), 75: ("❄️", "大雪"), 77: ("🌨️", "雪粒"), 80: ("🌦️", "驟雨"), 81: ("🌧️", "驟雨"), 82: ("🌧️", "大驟雨"),
       85: ("🌨️", "驟雪"), 86: ("❄️", "大驟雪"), 95: ("⛈️", "雷暴"), 96: ("⛈️", "雷暴夾雹"), 99: ("⛈️", "雷暴夾雹")}
WARN = {"wind warning": "大風警告", "snowfall warning": "降雪警告", "rainfall warning": "暴雨警告", "winter storm warning": "冬季風暴警告", "freezing rain warning": "凍雨警告",
        "extreme cold warning": "嚴寒警告", "arctic outflow warning": "北極寒流警告", "heat warning": "酷熱警告", "air quality warning": "空氣質素警告", "storm surge warning": "風暴潮警告",
        "special weather statement": "特別天氣聲明", "fog advisory": "大霧提示", "thunderstorm warning": "雷暴警告", "severe thunderstorm warning": "強雷暴警告"}
HKI = {**{i: "☀️" for i in (50, 70, 71, 72, 73, 74, 75)}, 51: "🌤️", 52: "🌤️", 53: "🌦️", 54: "🌦️", 60: "⛅", 61: "☁️", 62: "🌦️", 63: "🌧️", 64: "🌧️", 65: "⛈️",
       76: "☁️", 77: "🌤️", 80: "🌬️", 81: "🌤️", 82: "🌫️", 83: "🌫️", 84: "🌫️", 85: "🌫️", 90: "🔥", 91: "☀️", 92: "❄️", 93: "❄️"}


def richmond():
    u = ("https://api.open-meteo.com/v1/forecast?latitude=49.166&longitude=-123.137&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,wind_gusts_10m"
         "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset&forecast_days=14&timezone=America/Vancouver")
    d = get_json(u)
    c, y = d["current"], d["daily"]
    out = {"now": {"t": round(c["temperature_2m"]), "f": round(c["apparent_temperature"]), "h": round(c["relative_humidity_2m"]), "w": round(c["wind_speed_10m"]), "g": round(c["wind_gusts_10m"]),
                   "i": WMO.get(c["weather_code"], ("🌡️", ""))[0], "s": WMO.get(c["weather_code"], ("", "天氣不明"))[1], "at": c["time"][11:]}, "days": []}
    for n, day in enumerate(y["time"]):
        i, s = WMO.get(y["weather_code"][n], ("🌡️", ""))
        out["days"].append({"d": day, "i": i, "s": s, "hi": round(y["temperature_2m_max"][n]), "lo": round(y["temperature_2m_min"][n]),
                            "p": y["precipitation_probability_max"][n], "sr": y["sunrise"][n][11:], "ss": y["sunset"][n][11:]})
    return out


def warnings():
    d = get_json("https://api.weather.gc.ca/collections/weather-alerts/items?f=json&bbox=-123.3,49.0,-122.9,49.3&limit=50")
    out = {}
    for f in d["features"]:
        p = f["properties"]
        if "Richmond" in (p.get("feature_name_en") or "") and p.get("status_en") != "ended":
            en = p["alert_name_en"].lower()
            out[en] = {"zh": WARN.get(en, en), "end": (when(p.get("event_end_datetime")) or NOW).isoformat(timespec="minutes"), "text": (p.get("alert_text_en") or "").split("\n\nRemarks")[0].strip()[:300]}
    return list(out.values())


def hongkong():
    b = "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?lang=tc&dataType="
    now, nine, warn = get_json(b + "rhrread"), get_json(b + "fnd"), get_json(b + "warnsum")
    hk = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
    sun = get_json(f"https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=SRS&lang=tc&rformat=json&year={hk.year}&month={hk.month}&day={hk.day}")["data"][0]
    temp = next((x["value"] for x in now["temperature"]["data"] if x["place"] == "香港天文台"), now["temperature"]["data"][0]["value"])
    return {"t": temp, "h": now["humidity"]["data"][0]["value"], "i": HKI.get((now.get("icon") or [0])[0], "🌡️"), "at": now["temperature"]["recordTime"][:16].replace("T", " "), "sr": sun[1], "ss": sun[3],
            "warn": [w["name"] + (f"（{w['type']}）" if w.get("type") else "") for w in warn.values() if w.get("actionCode") != "CANCEL"], "general": nine["generalSituation"],
            "days": [{"d": x["forecastDate"], "wk": x["week"], "i": HKI.get(x["ForecastIcon"], "🌡️"), "hi": x["forecastMaxtemp"]["value"], "lo": x["forecastMintemp"]["value"], "s": x["forecastWeather"].rstrip("。"), "p": x.get("PSR", "")} for x in nine["weatherForecast"]]}


def tides():
    start = NOW.replace(hour=0, minute=0, second=0, microsecond=0)
    f = lambda d: d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    b = f"https://api-iwls.dfo-mpo.gc.ca/api/v1/stations/5cebf1e13d0f4a073c4bbf8c/data?from={f(start)}&to={f(start + dt.timedelta(days=7))}&time-series-code="
    pts = lambda u: [((when(x["eventDate"]) - start).total_seconds() / 86400, x["value"]) for x in get_json(u)]
    return {"start": start.date().isoformat(), "curve": pts(b + "wlp&resolution=SIXTY_MINUTES"), "hilo": pts(b + "wlp-hilo")}


def fred(series, n):
    rows = [(r[0], float(r[1])) for r in list(csv.reader(io.StringIO(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd={(NOW - dt.timedelta(days=500)).date()}", 40).decode())))[1:] if r[1] not in ("", ".")]
    return rows[-n:]


def fx():
    d = get_json(f"https://api.frankfurter.dev/v1/{(NOW - dt.timedelta(days=16)).date()}..?base=CAD&symbols=HKD")["rates"]
    return [(k, v["HKD"]) for k, v in sorted(d.items())][-10:]


def btc():
    d = get_json("https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days=10&interval=daily")["prices"]
    return [(dt.datetime.fromtimestamp(a / 1000, TZ).strftime("%Y-%m-%d %H:%M"), b) for a, b in d]


def boc():
    d = get_json("https://www.bankofcanada.ca/valet/observations/V39079/json?recent=330")["observations"]
    return sorted((x["d"], float(x["V39079"]["v"])) for x in d)


def gas():
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", get("https://www.affordableenergy.ca/", 40).decode("utf8", "replace"), flags=re.S)))
    m = re.search(r"Vancouver \| (\d{3}\.\d)\s*(?:([▲▼])\s*([\d.]+)¢)?", t)
    v = float(m[1])
    if not 80 < v < 350:
        raise ValueError(f"gas price out of range: {v}")
    return {"v": v, "chg": (1 if m[2] == "▲" else -1) * float(m[3]) if m[2] else 0}


def geocode(city, country):
    r = get_json("https://geocoding-api.open-meteo.com/v1/search?count=5&language=en&name=" + urllib.parse.quote(city)).get("results") or []
    hit = [x for x in r if country.lower() in (x.get("country") or "").lower() or (x.get("country") or "~").lower() in country.lower()]
    return (hit[0]["longitude"], hit[0]["latitude"]) if hit else None
