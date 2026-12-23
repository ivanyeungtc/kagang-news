"""Fetching, feed reading, number checks and Gemini calls. Standard library only."""
import base64, datetime as dt, email.utils, html, json, os, re, threading, time
import concurrent.futures as cf
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

TZ = dt.timezone(dt.timedelta(hours=-7))      # Vancouver, all year
UA = {"User-Agent": "kagang-news/1.0 (+https://github.com/ivanyeungtc/kagang-news)"}
NOW = dt.datetime.now(TZ)


def get(url, timeout=30, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def within(seconds, fn):
    """Run fn with a hard wall-clock limit. A socket timeout alone misses replies that trickle in."""
    box = {}
    def run():
        try: box["ok"] = fn()
        except Exception as e: box["err"] = e
    t = threading.Thread(target=run, daemon=True)
    t.start(); t.join(seconds)
    if t.is_alive():
        raise TimeoutError(f"no complete reply in {seconds}s")
    if "err" in box:
        raise box["err"]
    return box["ok"]


def get_json(url, **k):
    return json.loads(get(url, **k))


def clean(t):
    t = html.unescape(html.unescape(t or ""))
    t = re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", t, flags=re.S)
    return re.sub(r"\s+", " ", t).strip()


def when(t):
    t = (t or "").strip()
    if not t:
        return None
    try:
        d = email.utils.parsedate_to_datetime(t)
    except (ValueError, TypeError, IndexError):
        try:
            d = dt.datetime.fromisoformat(t.replace("Z", "+00:00"))
        except ValueError:
            return None
    return (d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)).astimezone(TZ)


def read_feed(f):
    """Return (feed, items, error). Items carry only what the feed itself publishes."""
    try:
        root = ET.fromstring(get(f["u"], 25).lstrip())
    except Exception as e:
        return f, [], str(e)[:80]
    out = []
    for n in root.iter():
        if n.tag.split("}")[-1] not in ("item", "entry"):
            continue
        d = {}
        for c in n:
            k = c.tag.split("}")[-1]
            if k == "link":
                if c.get("rel", "alternate") == "alternate":
                    d.setdefault("link", (c.get("href") or c.text or "").strip())
            elif k in ("title", "description", "summary", "encoded", "content", "pubDate", "published", "updated", "date"):
                d.setdefault(k, "".join(c.itertext()))
        title, link = clean(d.get("title")), d.get("link", "")
        body = max((clean(d.get(k)) for k in ("description", "summary", "encoded", "content")), key=len)
        pub = when(d.get("pubDate") or d.get("published") or d.get("date") or d.get("updated"))
        if title and link.startswith("http"):
            out.append({"title": title, "text": body[:900], "url": link, "pub": pub,
                        "n": f["n"], "g": f["g"], "t": f["t"], "o": f.get("o", 0)})
    return f, out, "" if out else "no items"


def read_feeds(feeds):
    with cf.ThreadPoolExecutor(10) as p:
        return list(p.map(read_feed, feeds))


# ---- number check: a figure in the Chinese text must exist in the source text ----
UNIT = {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6, "mn": 1e6, "billion": 1e9, "bn": 1e9, "b": 1e9, "trillion": 1e12,
        "千": 1e3, "萬": 1e4, "万": 1e4, "十萬": 1e5, "百萬": 1e6, "千萬": 1e7, "億": 1e8, "亿": 1e8, "十億": 1e9, "百億": 1e10, "千億": 1e11, "兆": 1e12, "萬億": 1e12}
NUM = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(萬億|千億|百億|十億|千萬|百萬|十萬|[千萬万億亿兆]|thousand|million|billion|trillion|bn|mn|[kmb]\b)?", re.I)
WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
WORDS |= {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)} | {"dozen": 12, "hundred": 100, "half": .5}
WNUM = re.compile(r"\b(" + "|".join(WORDS) + r")(?:[ -](one|two|three|four|five|six|seven|eight|nine)\b)?(?: (?:a )?(hundred|thousand|million|billion|trillion)\b)?", re.I)
CD = {c: i for i, c in enumerate("零一二三四五六七八九")} | {"〇": 0, "兩": 2}
CU = {"十": 10, "百": 100, "千": 1000}
CNUM = re.compile(r"(數|幾|上)?([〇零一二兩三四五六七八九十百千萬億]+)(成半|成(?!為|功|立|員|本|分|不變))?(多|幾|餘)?")
APPROX = re.compile(r"(?:逾|近|約|超過|接近|大約|將近|至少|最少|超)\s*$")


def small(run):
    """二千五百 → 2500, and the spoken short form 二百五 → 250."""
    n, tot, unit = 0, 0, 1
    for c in run:
        if c in CU: tot, n, unit = tot + (n or 1) * CU[c], 0, CU[c]
        elif c in "零〇": unit = 10
        else: n = CD[c]
    return tot + n * (unit // 10 if unit >= 100 and run[-2:-1] in CU else 1)


def big(run):
    """二千五百萬, 一億二千萬, 三萬五 and so on."""
    for u, v in (("億", 1e8), ("萬", 1e4)):
        if u in run:
            a, b = run.split(u, 1)
            tail = CD[b] * v / 10 if len(b) == 1 and b in CD else big(b.lstrip("零〇")) if b else 0
            return (big(a) if a else 1) * v + tail
    return small(run)


def chinese(t):
    """Figures written in Chinese numerals, as (text, value, loose). Dates, fractions and idioms are left out."""
    t = re.sub(r"[一二三四五六七八九十]+分之[一二三四五六七八九十]+|[〇零一二三四五六七八九十]+\s*(?:年|月|日|時|點|分(?!之)|號)|千方百計|百分之百|[百千億]萬富翁", " ", t)
    out = []
    for m in CNUM.finditer(t):
        few, run, cheng, more = m.groups()
        if few or re.search(r"[一二兩三四五六七八九]{2}", run):      # 數十萬, 三四十: no exact figure
            continue
        has = any(c in CD for c in run)
        if not ((cheng and has) or len(run) > 1 and (has or run[-1] in "萬億")) or run in ("千萬", "萬萬") or run[0] in "萬億":
            continue
        v = float(big(run.replace("萬億", ""))) * (1e12 if "萬億" in run else 1)
        if cheng:
            v = v * 10 + (5 if cheng == "成半" else 0)
        out.append((m.group(0), v, "more" if more else "about" if APPROX.search(t[:m.start()]) else ""))
    return out


def values(t):
    out = set()
    for a, u in NUM.findall(t):
        try:
            v = float(a.replace(",", ""))
        except ValueError:
            continue
        out.add(v)
        if u:
            out.add(v * UNIT[u.lower()])
    for a, b, u in WNUM.findall(t):
        v = WORDS[a.lower()] + (WORDS[b.lower()] if b else 0)
        out |= {float(v), v * ({"hundred": 100} | UNIT).get(u.lower(), 1)}
    out |= {v for _, v, _ in chinese(t)}
    out |= {float(a) * 10 for a in re.findall(r"(\d(?:\.\d)?)\s*成", t)}
    for c in re.findall(r"[一二兩三四五六七八九十]", t):
        out.add(float({"兩": 2}.get(c) or "一二三四五六七八九十".index(c) + 1))
    return out


def unsupported(sentence, source_values):
    """Figures in the sentence that the sources do not contain. Dates and clock times are skipped."""
    sentence = re.sub(r"(\d(?:\.\d)?)\s*成(?!為|功|立|員|本)", lambda m: f"{float(m[1]) * 10:g}%", sentence)
    s = re.sub(r"\d+\s*(?:年|月|日|時|點|分|號|/\d+)|\d{1,2}:\d\d|[A-Za-z][\w-]*\d[\w.-]*", " ", sentence)
    bad = []
    for a, u in NUM.findall(s):
        v = float(a.replace(",", "")) * (UNIT[u.lower()] if u else 1)
        if v <= 3:
            continue
        if not any(abs(v - x) <= 0.011 * max(abs(v), abs(x)) for x in source_values):
            bad.append(a + u)
    for word, v, loose in chinese(sentence):
        lo, hi = {"more": (v, v * 1.5), "about": (v * .9, v * 1.12)}.get(loose, (v * .989, v * 1.011))
        if v > 3 and not any(lo <= x <= hi for x in source_values):
            bad.append(word)
    return bad


PLACES = {"列治文": "Richmond", "本拿比": "Burnaby", "素里": "Surrey", "高貴林": "Coquitlam", "維多利亞市": "Victoria", "蘭里": "Langley"}


def places(t):
    """Canadian place names stay in English. 列治文山 is Richmond Hill, Ontario."""
    t = (t or "").replace("列治文山", "Richmond Hill")
    for zh, en in PLACES.items():
        t = t.replace(zh, en)
    names = "|".join(["Richmond Hill", *PLACES.values()])
    t = re.sub(rf"(?<=[\u4e00-\u9fff])({names})", r" \1", t)
    return re.sub(rf"({names})(?=[\u4e00-\u9fff])", r"\1 ", t)


def keep_supported(text, src):
    parts = re.findall(r"[^。！？]+[。！？]?", text or "")
    good = [p for p in parts if not unsupported(p, src)]
    return "".join(good).strip(), len(parts) - len(good)


# ---- Gemini ----
API = os.environ.get("GEMINI_API_BASE", "https://generativelanguage.googleapis.com/v1beta")
CALLS = []


def gemini(models, prompt, schema, images=(), label="", lite=()):
    """Try the strong models for up to five minutes, then settle for the lite ones."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise SystemExit("The repository secret GEMINI_API_KEY is missing or empty.")
    parts = [{"text": prompt}]
    for name, jpg in images:
        parts += [{"text": name}, {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(jpg).decode()}}]
    body = json.dumps({"contents": [{"role": "user", "parts": parts}],
                       "generationConfig": {"responseMimeType": "application/json", "responseSchema": schema,
                                            "maxOutputTokens": 60000}}).encode()
    last = ""
    dead, start = set(), time.time()
    for rnd, group in enumerate((models, models, list(lite) or models, list(lite) or models)):
        for m in [x for x in group if x not in dead]:
            t0 = time.time()
            if rnd < 2 and lite and t0 - start > 300:
                break
            try:
                r = json.loads(within(150, lambda: get(f"{API}/models/{m}:generateContent", 145, body,
                                                       {"Content-Type": "application/json", "x-goog-api-key": key})))
                c = (r.get("candidates") or [{}])[0]
                txt = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []) if not p.get("thought"))
                out = json.loads(txt)
                CALLS.append(f"{label}: {r.get('modelVersion', m)} {time.time() - t0:.0f}s")
                print("gemini", CALLS[-1], "tokens", r.get("usageMetadata", {}).get("totalTokenCount"))
                return out
            except urllib.error.HTTPError as e:
                msg = e.read().decode("utf8", "replace")
                last = f"HTTP {e.code} " + (" ".join(re.findall(r'"quota(?:Id|Value)": "([^"]+)"', msg)) or re.sub(r"\s+", " ", msg)[40:170])
                if e.code in (400, 403, 404) or (e.code == 429 and "PerDay" in msg):
                    dead.add(m)
            except (ValueError, OSError) as e:
                last = str(e)[:160]
            print(f"gemini {label}: {m} failed after {time.time() - t0:.0f}s: {last}")
        if not (rnd == 1 and lite):
            time.sleep(30)
    raise RuntimeError(f"Gemini failed for {label}: {last}")
