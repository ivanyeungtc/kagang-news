"""Build 加港晨報 on GitHub: python3 auto/build.py [full|data]

full  read feeds, write and check stories, add photos, refresh all data
data  refresh gas, markets, weather and tides only (no Gemini)
"""
import concurrent.futures as cf, datetime as dt, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as D
from news import IMP, TABS, accept, verify, write_group
from photos import add_photos
from render import page, pins
from util import CALLS, NOW, keep_supported, places, read_feeds, values, within
from util import unsupported

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT_DIR", "preview")
MODE = sys.argv[1] if len(sys.argv) > 1 else "full"
TODAY = NOW.date().isoformat()
LOG = []
HK = dt.timezone(dt.timedelta(hours=8))


# Vancouver start times. GitHub starts scheduled runs hours late or not at all, so edition.yml asks every
# 30 minutes, and the first run that arrives after a slot builds it. The others stop at once.
SLOTS = {"full": ("07:23", "12:08", "18:38"), "data": ("20:22",)}


def due(built, mode, now=NOW):
    """True if the latest slot for this mode has not been built yet."""
    past = [d for n in (0, 1) for t in SLOTS[mode] if (d := dt.datetime.combine(now.date() - dt.timedelta(days=n), dt.time.fromisoformat(t), now.tzinfo)) <= now]
    last = built.get(mode)
    return not last or dt.datetime.fromisoformat(last) < max(past)


def same(a, b):
    """Same business under slightly different names."""
    f = lambda t: re.sub(r"[^a-z0-9]", "", re.sub(r"（.*|restaurant", "", t.lower()))
    x, y = f(a), f(b)
    return a in b or (len(min(x, y, key=len)) >= 3 and (x in y or y in x))


def load(p): return json.load(open(p, encoding="utf-8"))


def save(p, t):
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


def ago(n): return (NOW.date() - dt.timedelta(days=n)).isoformat()


def new_day(st):
    """Archive yesterday's page and start an empty edition."""
    old, src = st["date"], f"{OUT}/index.html"
    if old and st["stories"] and os.path.exists(src):
        t = open(src, encoding="utf-8").read()
        t = t.replace('href="index.html"', f'href="{old}.html"')
        t = re.sub(r'href="archive/', 'href="', t)
        t = re.sub(r'(src|href)="(img/)', r'\1="../\2', t).replace('href="../archive/', 'href="../../archive/')
        t = t.replace('src="worldmap.js"', f'src="{old}-map.js"').replace("今日</a>", "</a>")
        t = t.replace('<span class="dpm" hidden role="menu">', f'<span class="dpm" hidden role="menu"><a href="../index.html" data-d="{TODAY}">今日最新</a>')
        save(f"{OUT}/archive/{old}.html", t)
        shutil.copy(f"{OUT}/worldmap.js", f"{OUT}/archive/{old}-map.js")
        for f in os.listdir(f"{OUT}/archive"):          # older pages: add this date, move the "today" link
            if re.fullmatch(r"\d{4}-\d\d-\d\d\.html", f) and f != f"{old}.html":
                a = open(f"{OUT}/archive/{f}", encoding="utf-8").read()
                a = re.sub(r'<a href="\.\./index\.html" data-d="[\d-]+">今日最新</a>', f'<a href="../index.html" data-d="{TODAY}">今日最新</a><a href="{old}.html" data-d="{old}">{old}</a>', a)
                save(f"{OUT}/archive/{f}", a)
        for tab in TABS:
            top = sorted([s for s in st["stories"] if s["tab"] == tab], key=lambda s: (-len({x["g"] for x in s["src"]}), -IMP[s["impact"]]))[:5]
            st["hot"] += [{"d": old, "tab": tab, "id": s["id"], "t": s["title"], "n": len({x["g"] for x in s["src"]}), "i": IMP[s["impact"]]} for s in top]
        st["history"] += [{"d": old, "id": s["id"], "tab": s["tab"], "title": s["title"]} for s in st["stories"]]
    st["hot"] = [h for h in st["hot"] if h["d"] >= ago(31)]
    st["history"] = [h for h in st["history"] if h["d"] >= ago(8)]
    st["stories"], st["comments"], st["date"] = [], {}, TODAY


def news(cfg, st):
    status = read_feeds(cfg["feeds"])
    items, seen = [], st["seen"]
    done = {x["u"] for s in st["stories"] for x in s["src"]}
    for f, got, err in status:
        if err:
            LOG.append(f"feed failed: {f['n']} {f['u']}: {err}")
        hours = {"food": 24 * 14, "richmond": 48, "bc": 48}.get(f["t"], 28)
        for x in got[:60]:
            if x["url"] in seen or x["url"] in done or (x["pub"] and not -3 < (NOW - x["pub"]).total_seconds() / 3600 < hours):
                continue
            items.append(x)
    uniq = {}
    for x in items:
        uniq.setdefault((x["url"], x["t"] == "food"), x)
    items = list(uniq.values())
    for n, x in enumerate(items, 1):
        x["i"] = n
    by_id = {x["i"]: x for x in items}
    print(f"{len(items)} new items from {sum(1 for s in status if s[1])}/{len(status)} feeds")
    failed, jobs = 0, []
    for tabs in cfg["groups"]:
        mine = [x for x in items if x["t"] in tabs or (x["t"] == "food" and "richmond" in tabs)
                or (x["t"] in ("tech", "hk", "world", "canada", "bc") and "cyber" in tabs and re.search(r"cyber|hack|breach|ransom|外洩|黑客|網絡攻擊|勒索", x["title"] + x["text"], re.I))]
        if mine:
            jobs.append((tabs, mine))

    def draft(job):
        tabs, mine = job
        try:
            r = write_group(cfg, tabs, mine, st, TODAY)
            r["wrote"] = len(r["stories"])
            verify(cfg, r, by_id, tabs, LOG, [x["name"] for x in st["incidents"]])
            return r
        except RuntimeError as e:
            LOG.append(str(e))
    with cf.ThreadPoolExecutor(3) as pool:
        drafts = list(pool.map(draft, jobs))
    for (tabs, mine), r in zip(jobs, drafts):
        if not r:
            failed += 1
            continue
        wrote = r["wrote"]
        n = accept(r, by_id, st, st["date"], LOG)
        print(f"{'+'.join(tabs)}: {len(mine)} items, {wrote} written, {len(r["stories"])} passed the check, {n} added")
        for c in r.get("comments", []):
            if c["tab"] in tabs and c["text"] and any(s["tab"] == c["tab"] for s in st["stories"]):
                src = " ".join(s["title"] + s["summary"] + s["detail"] for s in st["stories"] if s["tab"] == c["tab"])
                t = keep_supported(c["text"], values(src))[0]
                if t: st["comments"][c["tab"]] = t
        story_of = {x["u"]: s["id"] for s in st["stories"] for x in s["src"]}
        for w in r.get("upcoming", []):
            x = by_id.get(w["item"])
            if x and x["t"] != "food" and re.fullmatch(r"\d{4}-\d\d-\d\d", w["date"]) and TODAY <= w["date"] <= ago(-30) and not any(w["title"] == o["title"] or (story_of.get(x["url"]) and o.get("s") == story_of[x["url"]]) for o in st["watch"]):
                st["watch"].append({"d": w["date"], "t": w["time"] if re.fullmatch(r"\d\d:\d\d", w["time"] or "") else "", "z": w["hk"], "title": w["title"].rstrip("。"), "why": w["why"], "s": story_of.get(x["url"])})
        for f in r.get("food", []):
            x = by_id.get(f["item"])
            if x and x["t"] == "food" and not any(same(f["name"], o["name"]) for o in st["food"]) and not unsupported(f["text"], values(x["title"] + x["text"])):
                st["food"].insert(0, {**{k: f[k] for k in ("name", "area", "address", "status", "cuisine", "text")}, "u": x["url"], "n": x["n"], "last": TODAY, "since": (x["pub"] or NOW).strftime("%m/%d")})
        h = r.get("hsi") or {}
        x = by_id.get(h.get("item"))
        if h.get("found") and x and x["pub"] and 5000 < h["value"] < 90000 and any(abs(v - h["value"]) < 1.01 for v in values(x["title"] + " " + x["text"])) and re.search(r"收市|收報|全日", x["title"] + x["text"]) and x["pub"].astimezone(HK).hour >= 16:
            day = x["pub"].astimezone(HK).date().isoformat()
            st["hsi"] = [o for o in st["hsi"] if o["d"] != day] + [{"d": day, "v": h["value"]}]
            st["hsi"] = sorted(st["hsi"], key=lambda o: o["d"])[-20:]
        gone = {c["no"] for c in r.get("resolved", [])}
        if len(gone) <= 5:
            st["incidents"] = [x for n, x in enumerate(st["incidents"], 1) if n not in gone]
        for c in r.get("incidents", []):
            x = by_id.get(c["item"])
            if not x or any(c["name"][:8].lower() in (o["name"] + o.get("label", "")).lower() or same(c["name"], o.get("label") or o["name"]) for o in st["incidents"]):
                continue
            o = {k: c[k] for k in ("name", "region", "what")} | {"u": x["url"], "n": x["n"], "since": TODAY, "last": TODAY, "s": story_of.get(x["url"])}
            try:
                p = D.geocode(c["city"], c["country"])
                if p: o.update(x=round(p[0] + 180, 1), y=round(90 - p[1], 1), label=f"{c['name']}（{c['city']}）")
            except Exception as ex:
                LOG.append(f"geocode {c['city']}: {ex}")
            st["incidents"].append(o)
    for x in items:
        if x["t"] != "food": seen[x["url"]] = TODAY
    if failed == len(jobs) and jobs:
        sys.exit("Gemini wrote nothing. The previous page is unchanged.\n" + "\n".join(LOG))
    if failed:      # let the next run retry the items of a failed group
        bad = [g for g in cfg["groups"] if not any(c.startswith("check " + "+".join(g)) for c in CALLS)]
        for x in items:
            if any(x["t"] in g for g in bad): seen.pop(x["url"], None)
    return status


def refresh(cfg, st):
    d = {}
    def part(k, f):
        try: d[k] = within(90, f)
        except Exception as e: LOG.append(f"data failed: {k}: {str(e)[:100]}"); d[k] = st["cache"].get(k)
        if d[k]: st["cache"][k] = d[k]
    for k, f in {"wx": D.richmond, "warn": D.warnings, "hk": D.hongkong, "tide": D.tides, "fx": D.fx, "spx": lambda: D.fred("SP500", 10), "ndq": lambda: D.fred("NASDAQCOM", 10),
                 "btc": D.btc, "boc": D.boc, "fed": lambda: D.fred("DFEDTARU", 370)}.items():
        part(k, f)
    if any("data failed: warn" in x for x in LOG): d["warn"] = []
    try:
        st["gas"] = (st["gas"] + [{"t": NOW.strftime("%Y-%m-%d %H:%M"), **D.gas()}])[-60:]
    except Exception as e:
        LOG.append(f"data failed: gas: {str(e)[:100]}")
    d["market"] = {k: d.get(k) for k in ("fx", "spx", "ndq", "btc", "boc", "fed")} | {"next": cfg["rate_meetings"]}
    return d


def main():
    cfg = load(f"{HERE}/config.json")
    sp = f"{OUT}/state.json"
    st = load(sp if os.path.exists(sp) else f"{HERE}/seed.json")
    for k, v in (("comments", {}), ("cache", {}), ("status", []), ("built", {})): st.setdefault(k, v)
    global MODE
    if os.environ.get("SCHEDULED"):
        MODE = next((m for m in ("full", "data") if due(st["built"], m)), "")
        if not MODE:
            print("The latest slot is already built. Nothing to do.")
            return
        print(f"Building the latest slot: {MODE}")
    if MODE == "full":
        if st["date"] != TODAY and (NOW.hour >= 5 or not st["date"]): new_day(st)      # a build after midnight still belongs to the day before
        status = news(cfg, st)
        st["status"] = [[{k: f[k] for k in ("n", "t")}, len(i), er] for f, i, er in status]
        try: add_photos(cfg, st, OUT, LOG)
        except Exception as e: LOG.append(f"photos stopped: {str(e)[:160]}")
    status = [(f, [0] * n, er) for f, n, er in st["status"]]
    st["built"] |= {m: NOW.isoformat(timespec="minutes") for m in {MODE, "data"}}      # a full build refreshes the data too
    for s in st["stories"]:
        s.update({k: places(s[k]) for k in ("title", "summary", "why", "detail", "analysis")})
    for w in st["watch"]:
        w.update({k: places(w[k]) for k in ("title", "why")})
    for f in st["food"]:
        if f.get("text"): f["text"] = places(f["text"])
    st["comments"] = {k: places(v) for k, v in st["comments"].items()}
    st["watch"] = [w for w in st["watch"] if w["d"] >= ago(5)]
    st["food"] = [f for f in st["food"] if f["last"] >= ago(14)][:24]
    st["incidents"] = [x for x in st["incidents"] if x["last"] >= ago(45)]
    st["seen"] = {u: d for u, d in st["seen"].items() if d >= ago(15)}
    d = refresh(cfg, st)
    arch = {}
    for base, href in (("archive", "../archive/" if OUT != "." else "archive/"), (f"{OUT}/archive", "archive/")):
        for f in os.listdir(base) if os.path.isdir(base) else []:
            if re.fullmatch(r"\d{4}-\d\d-\d\d\.html", f): arch[f[:10]] = href + f
    arch.pop(st["date"], None)
    corr = load(f"{HERE}/corrections.json") if os.path.exists(f"{HERE}/corrections.json") else []
    tpl = open(f"{HERE}/template.html", encoding="utf-8").read()
    os.makedirs(f"{OUT}/img", exist_ok=True)
    if OUT != ".":
        for f in ("favicon.png", "logo-192.png", "logo-leaf.png"): shutil.copy(f"img/{f}", f"{OUT}/img/{f}")
    save(f"{OUT}/index.html", page(tpl, cfg, st, d, status, corr, arch, st["date"]))
    save(f"{OUT}/worldmap.js", open(f"{HERE}/worldmap.template.js", encoding="utf-8").read().replace("{{PINS}}", pins(st)))
    save(sp, json.dumps(st, ensure_ascii=False, indent=1))
    n = {t: [sum(s["tab"] == t for s in st["stories"]), sum(bool(s["photo"]) for s in st["stories"] if s["tab"] == t)] for t in TABS}
    rep = [f"## 加港晨報 {st['date']} {NOW:%H:%M} ({MODE})", "", "| Tab | Stories | Photos |", "| --- | --- | --- |"] + [f"| {TABS[t]} | {a} | {b} |" for t, (a, b) in n.items()] + ["", "Gemini: " + ("; ".join(CALLS) or "not used"), ""] + ["- " + x for x in LOG]
    print("\n".join(rep))
    if os.environ.get("GITHUB_STEP_SUMMARY"): save(os.environ["GITHUB_STEP_SUMMARY"], "\n".join(rep))


if __name__ == "__main__":
    main()
