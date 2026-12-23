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
WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}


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
    for w in re.findall(r"[a-z]+", t.lower()):
        if w in WORDS:
            out.add(float(WORDS[w]))
    for c in re.findall(r"[一二兩三四五六七八九十]", t):
        out.add(float({"兩": 2}.get(c) or "一二三四五六七八九十".index(c) + 1))
    return out


def unsupported(sentence, source_values):
    """Figures in the sentence that the sources do not contain. Dates and clock times are skipped."""
    s = re.sub(r"\d+\s*(?:年|月|日|時|點|分|號|/\d+)|\d{1,2}:\d\d|[A-Za-z][\w-]*\d[\w.-]*", " ", sentence)
    bad = []
    for a, u in NUM.findall(s):
        v = float(a.replace(",", "")) * (UNIT[u.lower()] if u else 1)
        if v <= 3:
            continue
        if not any(abs(v - x) <= 0.011 * max(abs(v), abs(x)) for x in source_values):
            bad.append(a + u)
    return bad


def keep_supported(text, src):
    parts = re.findall(r"[^。！？]+[。！？]?", text or "")
    good = [p for p in parts if not unsupported(p, src)]
    return "".join(good).strip(), len(parts) - len(good)


# ---- Gemini ----
API = os.environ.get("GEMINI_API_BASE", "https://generativelanguage.googleapis.com/v1beta")
CALLS = []


def gemini(models, prompt, schema, images=(), label="", lite=()):
    """Try the strong models for up to six minutes, then settle for the lite ones."""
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
