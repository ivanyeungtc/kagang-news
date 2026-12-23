"""Fill the page template. All outside text is escaped here."""
import datetime as dt, html, json, re, urllib.parse
from util import NOW, TZ
from news import IMP, TABS, age, order

e = lambda t: html.escape(str(t or ""), quote=True)
IL = {"h": "高影響", "m": "中影響", "l": "低影響"}
WD = "一二三四五六日"
CN = "〇一二三四五六七八九"
FOOD = {"新開": "#2e7d32", "即將開業": "#b26a00", "結業": "#c62828", "搬遷": "#1565c0"}
D = dt.date.fromisoformat


def cn(n):
    return ("" if n < 20 else CN[n // 10]) + ("十" if n > 9 else "") + (CN[n % 10] if n % 10 else "") if n else "〇"


def md(d): return f"{d.month} 月 {d.day} 日"


def clock(iso, today):
    t = dt.datetime.fromisoformat(iso).astimezone(TZ)
    return t.strftime("%H:%M") if t.date().isoformat() == today else f"{t.month}/{t.day} {t:%H:%M}"


def dateline(today, archives):
    d = D(today)
    a = [f'<a href="index.html" data-d="{today}" aria-current="page">{md(d)}（{WD[d.weekday()]}）今日</a>']
    a += [f'<a href="{e(h)}" data-d="{k}">{md(D(k))}（{WD[D(k).weekday()]}）</a>' for k, h in sorted(archives.items(), reverse=True)]
    y = "".join(CN[int(c)] for c in str(d.year))
    return (f'<div class="dateline"><span class="dpick"><button type="button" aria-haspopup="true" aria-expanded="false" title="揀日子睇舊報（月曆）">{y}年{cn(d.month)}月{cn(d.day)}日　星期{WD[d.weekday()]} ▾</button>'
            f'<span class="dpm" hidden role="menu">{"".join(a)}</span></span><span>最後更新 {NOW:%H:%M}</span></div>')


def wx_line(w, warn):
    if not w:
        return ""
    n, d, t = w["now"], w["days"][0], w["days"][1]
    al = "　｜　<span>⚠️ " + "、".join(e(x["zh"]) for x in warn) + "</span>" if warn else ""
    return (f'<div class="wx" style="margin-top:6px;font-size:15px"><span title="Richmond 而家：{e(n["s"])}"><b>Richmond</b>　{n["i"]}{e(n["s"])} <b>{n["t"]}°</b> <small style="opacity:.7">體感 {n["f"]}°</small></span>'
            f'　｜　<span>最高 {d["hi"]}° 最低 {d["lo"]}°</span>　｜　<span>明日 {t["i"]}{e(t["s"])}</span>{al}</div>'
            + '<div style="font-size:12.5px;color:var(--mute);margin-top:4px">GitHub 預覽版・由 Gemini 撰寫，仲喺測試中・<a href="../index.html">返去正式版</a></div>')


def photo(s, lead=False):
    p = s["photo"]
    if not p:
        return ""
    return (f'<figure class="nph"><img src="{e(p["f"])}" alt="{e(p["cap"])}"{"" if lead else " loading=" + chr(34) + "lazy" + chr(34)} decoding="async" width="{p["w"]}" height="{p["h"]}">'
            f'<figcaption>資料圖片：{e(p["cap"])}｜{e(p["by"])}／<a href="{e(p["page"])}" target="_blank" rel="noopener">Wikimedia Commons</a>（{e(p["lic"])}）</figcaption></figure>')


def tags(s):
    seen, o = set(), []
    for x in s["src"]:
        if x["u"] not in seen:
            seen.add(x["u"]); o.append(f'<a href="{e(x["u"])}">{e(x["n"])}</a>')
    return '<div class="tags">' + "".join(o) + "</div>"


def stamp(s, today):
    u = f'<span class="stamp upd">更新 {clock(s["updated"], today)}</span>' if s["updated"] else ""
    return f'<span class="stamp pub"><time datetime="{e(s["pub"])}">{clock(s["pub"], today)}</time></span>{u}'


def article(s, today, arch):
    pts = "".join(f'<li><a href="{e(x["u"])}">{e(x["n"])}</a>{"：" + e(x["p"]) if x["p"] else ""}</li>' for x in s["src"])
    why = f'<p class="why">對你嘅影響：{e(s["why"])}</p>' if s["why"] else ""
    det = f'<h4>綜合報道</h4><p>{e(s["detail"])}</p>' if s["detail"] else ""
    ana = f'<h4>Gemini 分析</h4><p class="ana">以下是 AI 分析，不是新聞事實。{e(s["analysis"])}</p>' if s["analysis"] else ""
    r = s["rel"]
    rel = f'<p class="rel">相關新聞：<a href="{e(arch[r["d"]])}#{e(r["id"])}">{md(D(r["d"]))}舊報：{e(r["title"])}</a></p>' if r and r["d"] in arch else ""
    n = len({x["g"] for x in s["src"]})
    return (f'<article id="{s["id"]}" data-sid="{s["sid"]}" data-src="{n}"><div class="badges"><span class="imp {s["impact"]}">{IL[s["impact"]]}</span><span class="chk">{e(s["check"])}</span>{stamp(s, today)}</div>'
            f'<h3>{e(s["title"])}</h3>{photo(s)}<p>{e(s["summary"])}</p>{why}<details class="more"><summary>詳細分析</summary><div class="dv">{det}<h4>各來源點講</h4><ul>{pts}</ul>'
            f'<h4>核實結果</h4><ul><li><b>{e(s["check"])}</b>：{n} 個獨立來源。程式按來源數目判斷，冇讀全文。</li></ul>{ana}</div></details>{rel}{tags(s)}</article>\n')


def latest(st, today):
    o = sorted(st, key=age)
    o = sorted(o[:12], key=lambda s: (-IMP[s["impact"]], age(s)))      # the 12 newest, most important first
    def li(s):
        t = "更新 " + clock(s["updated"], today) if s["updated"] else clock(s["pub"], today)
        return (f'<li data-imp="{s["impact"]}"><div class="meta"><time class="lt">{t}</time>・{TABS[s["tab"]]}・<b>{IL[s["impact"]]}</b>・{e(s["check"])}</div>'
                f'<button type="button" data-tab="{s["tab"]}" data-story="{s["id"]}">{e(s["title"])}</button><p>{e(s["summary"].split("。")[0])}。</p></li>\n')
    more = f'<details class="lmore"><summary>更多（{len(o) - 2}）</summary><ol start="3">{"".join(map(li, o[2:]))}</ol></details>' if len(o) > 2 else ""
    return f'<aside class="latest" aria-labelledby="latest-h"><h3 id="latest-h">最新消息</h3>\n<ol class="ltop">{"".join(map(li, o[:2]))}</ol>\n{more}\n</aside>'


def spark(v, note, label):
    if len(v) < 2:
        return ""
    lo, hi = min(v), max(v)
    pts = " ".join(f"{200 * n / (len(v) - 1):.1f},{25 - 22 * ((x - lo) / (hi - lo) if hi > lo else .5):.1f}" for n, x in enumerate(v))
    c = "var(--up)" if v[-1] >= v[0] else "var(--red)"
    return (f'<div class="spark"><svg viewBox="0 0 200 28" preserveAspectRatio="none" role="img" aria-label="{e(label)}走勢"><polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2" vector-effect="non-scaling-stroke"/></svg><small>{e(note)}</small></div>')


def arrow(x, dp=0, unit=""):
    return f'{"▲" if x > 0 else "▼" if x < 0 else "—"} {abs(x):,.{dp}f}{unit}'


def market(m, st):
    def row(icon, name, when, val, extra="", sp=""):
        return f'<div class="mk"><span><i class="mki" aria-hidden="true">{icon}</i>{name}<small>{e(when)}</small></span><b{" style=" + chr(34) + "font-size:18px;white-space:nowrap" + chr(34) if len(val) > 9 else ""}>{val}</b>{extra}{sp}</div>\n'
    pill = lambda t: f'<i class="pill">{t}</i>'
    col = lambda x, t: f'<small style="color:var(--{"up" if x >= 0 else "red"})">{t}</small>'
    sh = lambda d: f"{int(d[5:7])}/{int(d[8:10])}"
    o, src = [], []
    g = st["gas"]
    if g:
        a = g[-1]
        ex = col(-a.get("chg", 0), arrow(a["chg"], 1, "¢")) if a.get("chg") else ""
        o.append(row('<i class="fuel">⛽</i>', "大溫汽油", f'{sh(a["t"])} {a["t"][11:]} 讀', f'{a["v"]}¢', ex, spark([x["v"] for x in g[-10:]], f"近 {len(g[-10:])} 次讀數", "大溫汽油")))
        src.append("汽油：Canadians for Affordable Energy（Gas Wizard）嘅 Vancouver 普通汽油一般價，唔係 Richmond 最平價")
    if m.get("fx"):
        f = m["fx"]; p = (f[-1][1] / f[0][1] - 1) * 100
        o.append(row('<i class="pill">CAD→HKD</i>', "加元兌港元", sh(f[-1][0]), f"{f[-1][1]:.3f}", "", spark([x[1] for x in f], f"近 {len(f)} 日 {arrow(p, 1, '%')}", "加元兌港元")))
        src.append("匯率：歐洲央行參考價（Frankfurter）")
    for k, n, pl in (("spx", "標普 500", "S&amp;P 500"), ("ndq", "納指", "NASDAQ")):
        if m.get(k):
            v = m[k]; c = v[-1][1] - v[-2][1]
            o.append(row(pill(pl), n, sh(v[-1][0]) + " 收市", f"{v[-1][1]:,.0f}", col(c, f"{arrow(c)}（{abs(c / v[-2][1] * 100):.2f}%）"), spark([x[1] for x in v], f"近 {len(v)} 個交易日", n)))
    if m.get("spx") or m.get("ndq"):
        src.append("美股：聖路易斯聯儲銀行 FRED 收市數字")
    if m.get("btc"):
        v = m["btc"]; p = (v[-1][1] / v[0][1] - 1) * 100
        o.append(row('<i class="coin">₿</i>', "比特幣", f"{sh(v[-1][0])} {v[-1][0][11:]}", f"US${v[-1][1]:,.0f}", "", spark([x[1] for x in v], f"近 10 日 {arrow(p, 1, '%')}", "比特幣")))
        src.append("比特幣：CoinGecko")
    h = st["hsi"]
    if h:
        c = h[-1]["v"] - h[-2]["v"] if len(h) > 1 else 0
        o.append(row(pill("HSI"), "恒生指數", sh(h[-1]["d"]) + " 收市", f'{h[-1]["v"]:,.0f}', col(c, f'{arrow(c)}（同 {sh(h[-2]["d"])} 比）') if len(h) > 1 else "", spark([x["v"] for x in h[-10:]], f"近 {len(h[-10:])} 個收市", "恒生指數")))
        src.append("恒指：由新聞報道嘅收市點數")
    for k, n, pl in (("boc", "加拿大央行利率", "BoC"), ("fed", "美國聯儲局利率", "Fed")):
        if m.get(k):
            v = m[k]; ch = [(v[0][0], v[0][1])]
            for a in v:
                if a[1] != ch[-1][1]: ch.append(a)
            last, prev = ch[-1], ch[-2] if len(ch) > 1 else None
            val = f"{last[1] - .25:.2f}–{last[1]:.2f}%" if k == "fed" else f"{last[1]:.2f}%"
            ex = col(last[1] - prev[1], f'{sh(last[0])} 生效 {arrow(last[1] - prev[1], 2)}') if prev else ""
            nx = m["next"].get(k, "")
            if nx >= NOW.date().isoformat(): ex += f'<small style="color:var(--mute)">下次議息 {sh(nx)}</small>'
            o.append(row(pill(pl), n, "", val, ex, spark([x[1] for x in v[::7]] + [v[-1][1]], "近一年", n)))
    if m.get("boc") or m.get("fed"):
        src.append("利率：加拿大央行、FRED")
    return f'<h3>市況</h3><div class="mkg">\n{"".join(o)}</div><details class="more" style="font-size:13px"><summary>數據來源</summary><p>{"；".join(src)}。綠色代表期內上升，紅色代表下跌。</p></details>'


def lead(st, today, m, state):
    o = order([s for s in st if age(s) <= 24]) or order(st)      # nothing over a day old leads the paper
    if not o:
        return f'<div class="lead"><div><h2>今期未有新聞</h2></div><aside class="box">{market(m, state)}</aside></div>'
    pic = [s for s in o[:6] if s["photo"] and s["impact"] == o[0]["impact"]]
    top = o[0] if o[0]["photo"] or not pic else pic[0]
    rest = [s for s in o if s is not top]
    subs = []
    for s in rest:
        if len(subs) < 2 and s["tab"] not in [x["tab"] for x in subs] + [top["tab"]]: subs.append(s)
    kick = lambda n, s: f'<div class="kick">{n}・{TABS[s["tab"]]}・{IL[s["impact"]]}{"・" + e(s["check"]) if n == "今日頭條" else ""}{stamp(s, today)}</div>'
    sh = "".join(f'<div class="sh">{kick("頭條" + "二三"[n], s)}<h3><button type="button" data-tab="{s["tab"]}" data-story="{s["id"]}">{e(s["title"])}</button></h3>'
                 + (photo(s).replace('class="nph"', 'class="nph shf"') if s["photo"] else "") + "<small>按標題睇全文</small></div>" for n, s in enumerate(subs))
    why = f'<p class="why">對你嘅影響：{e(top["why"])}</p>' if top["why"] else ""
    return (f'<div class="lead">\n<div>\n{kick("今日頭條", top)}<h2>{e(top["title"])}</h2>{photo(top, True)}<p>{e(top["summary"])}</p>{why}{tags(top)}\n<div class="subheads">{sh}</div>\n</div>\n<aside class="box">\n{market(m, state)}\n</aside>\n</div>')


def watch(state, today):
    li = []
    for w in sorted(state["watch"], key=lambda w: (w["d"], w["t"] or "99")):
        d = D(w["d"])
        s = next((x for x in state["stories"] if x["id"] == w.get("s")), None)
        t = f'<button type="button" data-tab="{s["tab"]}" data-story="{s["id"]}">{e(w["title"])}</button>' if s else e(w["title"])
        z = ' data-z="香港"' if w["z"] else ""
        hk = "（香港）" if w["z"] else ""
        tm = f' data-t="{w["t"]}"' if w["t"] else ""
        li.append(f'<li data-d="{w["d"]}"{tm}{z}><b>周{WD[d.weekday()]}（{d.month}/{d.day}）{w["t"]}{hk}</b>{t}。<span>{e(w["why"])}</span></li>')
    return f'<aside class="watchbox" id="watch" data-from="{today}"><h3>今個星期要留意</h3><ul>\n' + "\n".join(li) + "</ul></aside>"


def day(d, wk, i, hi, lo, s, p):
    return f'<div class="wxd"><div class="wxdd">{d.month}/{d.day}<br><small>{wk}</small></div><div class="wxi">{i}</div><div class="wxt"><b>{hi}°</b> <span>{lo}°</span></div><div class="wxs">{e(s)}</div><div class="wxp">💧 {e(p)}</div></div>'


def tide_svg(t):
    if not t:
        return "<p>今次攞唔到潮汐資料。</p>"
    v = [x[1] for x in t["curve"] + t["hilo"]]
    lo, hi = min(0, min(v)), max(4.5, max(v))
    X, Y = lambda d: 40 + 150 * d, lambda m: 160 - 140 * (m - lo) / (hi - lo)
    o, s = [], D(t["start"])
    for n in range(8):
        o.append(f'<line x1="{X(n):.1f}" y1="20" x2="{X(n):.1f}" y2="160" stroke="#ddd"/>')
        if n < 7:
            d = s + dt.timedelta(days=n)
            o.append(f'<text x="{X(n) + 75:.1f}" y="180" text-anchor="middle" font-size="12" fill="currentColor">{d.month}/{d.day} {WD[d.weekday()]}</text>')
    o += [f'<line x1="40" y1="{Y(k):.1f}" x2="1090" y2="{Y(k):.1f}" stroke="#ddd"/><text x="36" y="{Y(k) + 3:.1f}" font-size="10" fill="currentColor" text-anchor="end">{k}m</text>' for k in range(int(lo), int(hi) + 1)]
    curve = sorted([p for p in t["curve"] + t["hilo"] if 0 <= p[0] <= 7])
    o.insert(0, f'<path d="M{" L".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in curve)}" fill="none" stroke="#1a73e8" stroke-width="2"/>')
    h = t["hilo"]
    for n, (a, b) in enumerate(h):
        near = [h[k][1] for k in (n - 1, n + 1) if 0 <= k < len(h)]
        top = b > max(near) if near else True
        mins = round(a * 1440) % 1440
        o.append(f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="3.5" fill="{"#1a73e8" if top else "#e8710a"}"/><text x="{X(a):.1f}" y="{Y(b) + (-8 if top else 15):.1f}" text-anchor="middle" font-size="10" fill="currentColor">{mins // 60:02d}:{mins % 60:02d}</text>')
    now = (NOW - dt.datetime.combine(s, dt.time(), TZ)).total_seconds() / 86400
    if 0 <= now <= 7:
        o.append(f'<line x1="{X(now):.1f}" y1="20" x2="{X(now):.1f}" y2="160" stroke="#ea4335" stroke-dasharray="4 3"/>')
    return (f'<figure style="margin:6px 0"><div style="overflow-x:auto"><svg id="tidesvg" data-x0="40" data-pw="1050" data-days="7" data-hmin="{lo:.2f}" data-hmax="{hi:.2f}" viewBox="0 0 1110 195" style="min-width:900px;width:100%;touch-action:pan-x;cursor:crosshair" role="img" aria-label="Steveston 七日潮汐曲線">'
            + "".join(o) + '</svg></div><figcaption class="note">藍點高潮・橙點低潮，紅線係而家。用手指或滑鼠喺圖上拉，就睇到該時間嘅預測水位。</figcaption></figure>')


def rwx(w, warn, t):
    if not w:
        return '<aside class="ongoing"><h3>Richmond 天氣</h3><p>今次攞唔到天氣資料。</p></aside>'
    n, d0 = w["now"], w["days"][0]
    al = "".join(f'<p style="margin:6px 0">⚠️ <b>{e(x["zh"])}</b>（加拿大環境部，至 {dt.datetime.fromisoformat(x["end"]):%m/%d %H:%M}）<br><small lang="en">{e(x["text"])}</small></p>' for x in warn) or '<p style="margin:6px 0">✅ 現時冇天氣警告</p>'
    days = "".join(day(D(x["d"]), "星期" + WD[D(x["d"]).weekday()], x["i"], x["hi"], x["lo"], x["s"], f'{x["p"]}%') for x in w["days"])
    return (f'<aside class="ongoing" id="wxbox" style="margin:0"><h3>Richmond 天氣</h3><div class="wxnow"><div class="wxbig">{n["i"]}</div><div><div class="wxtemp">{n["t"]}°C</div><div>{e(n["s"])}・體感 {n["f"]}°C・濕度 {n["h"]}%</div>'
            f'<div class="note">今日最高 {d0["hi"]}°C、最低 {d0["lo"]}°C・風速每小時 {n["w"]} 公里、陣風 {n["g"]} 公里・讀數 {n["at"]}</div></div><div class="wxsun"><div>🌅 日出 <b>{d0["sr"]}</b></div><div>🌇 日落 <b>{d0["ss"]}</b></div></div></div>{al}'
            f'<h4>未來十四日</h4><div class="wxdays">{days}</div><h4>🌊 Steveston 潮汐</h4>{tide_svg(t)}<details class="note" style="margin:10px 0 0;font-size:12px"><summary>資料來源</summary>天氣：Open-Meteo（CC BY 4.0）；警告：加拿大環境及氣候變化部；潮汐：加拿大水文服務局 Steveston 站（07607）預測。七日後嘅預報變化大。</details></aside>')


def hkwx(h):
    if not h:
        return '<aside class="ongoing"><h3>香港天氣</h3><p>今次攞唔到天氣資料。</p></aside>'
    al = "".join(f'<p style="margin:6px 0">⚠️ {e(x)}</p>' for x in h["warn"]) or '<p style="margin:6px 0">✅ 現時冇天氣警告</p>'
    days = "".join(day(D(f'{x["d"][:4]}-{x["d"][4:6]}-{x["d"][6:]}'), e(x["wk"]), x["i"], x["hi"], x["lo"], x["s"], f'落雨機會{x["p"]}') for x in h["days"])
    return (f'<aside class="ongoing" id="hkwx" style="margin:0"><h3>香港天氣</h3><div class="wxnow"><div class="wxbig">{h["i"]}</div><div><div class="wxtemp">{h["t"]}°C</div><div>濕度 {h["h"]}%</div><div class="note">天文台讀數：香港時間 {e(h["at"])}</div></div>'
            f'<div class="wxsun"><div>🌅 日出 <b>{h["sr"]}</b></div><div>🌇 日落 <b>{h["ss"]}</b></div><div class="note">香港時間</div></div></div>{al}<h4>未來九日</h4><div class="wxdays">{days}</div><p class="note">{e(h["general"])}</p>'
            '<details class="note" style="margin:10px 0 0;font-size:12px"><summary>資料來源</summary>香港天文台開放數據。</details></aside>')


def food_card(f):
    if f.get("html"):
        return f["html"]
    q = urllib.parse.quote_plus(f'{f["name"]} {f["address"]} {f["area"]} BC')
    return (f'<article style="border:1px solid rgba(0,0,0,.12);border-radius:8px;padding:10px 12px;margin:0 0 10px"><h4 style="margin:0 0 4px"><span style="display:inline-block;font-size:12px;font-weight:700;color:#fff;background:{FOOD.get(f["status"], "#555")};border-radius:4px;padding:1px 7px;margin-right:6px;vertical-align:2px">{e(f["status"])}</span>'
            f'<a href="https://www.google.com/maps/search/?api=1&amp;query={q}" target="_blank" rel="noopener">{e(f["name"])}（{e(f["area"])}） 📍</a></h4><p class="rt" style="margin:0 0 4px;font-size:13px;opacity:.85">🍽️ {e(f["cuisine"])}</p><p style="margin:0">{e(f["text"])}</p>'
            f'<p class="chk" style="margin:4px 0 0">單一來源・<a href="{e(f["u"])}">{e(f["n"])}</a>・{e(f["since"])}</p></article>')


def cyber_top(state):
    li = "".join(f'<li>{x["html"]}</li>' if x.get("html") else
                 f'<li><span class="note">〔{e(x["region"])}〕</span>{(chr(60) + "a href=" + chr(34) + "#" + x["s"] + chr(34) + ">" + e(x["name"]) + "</a>") if any(s["id"] == x.get("s") for s in state["stories"]) else "<b>" + e(x["name"]) + "</b>"}：{e(x["what"])}（<a href="{e(x["u"])}">{e(x["n"])}</a>，{md(D(x["since"]))}）</li>' for x in state["incidents"])
    return ('<div class="ongoing" style="background:none"><h3>世界地圖：進行中網絡攻擊</h3><figure id="wmap-fig" style="margin:10px 0 4px"><svg viewBox="0 10 360 140" width="100%" role="img" aria-label="世界地圖"></svg><figcaption class="note"></figcaption></figure></div>'
            f'<aside class="ongoing"><details class="ongd"><summary style="cursor:pointer;list-style-position:inside"><h3 style="display:inline;border:0;margin:0;padding:0">進行中事件：{len(state["incidents"])} 宗</h3></summary><ol>{li}</ol></details></aside>')


def pins(state):
    o = []
    for n, x in enumerate(state["incidents"], 1):
        if "x" in x:
            o.append(f'<g transform="translate({x["x"]:.1f},{x["y"]:.1f}) scale(0.9)"><title>{n} {e(x.get("label") or x["name"])}</title><path d="M0,0 C-1.2,-2.4 -3.6,-4.2 -3.6,-6.8 A3.6,3.6 0 1 1 3.6,-6.8 C3.6,-4.2 1.2,-2.4 0,0Z" fill="#ea4335" stroke="#a50e0e" stroke-width="0.4"/>'
                     f'<text x="0" y="-5.6" font-size="3.4" font-family="sans-serif" font-weight="700" fill="#fff" text-anchor="middle">{n}</text></g>')
    return json.dumps("".join(o), ensure_ascii=False)[1:-1].replace("</", "<\\/")


def sections(state, d, today, arch):
    o = []
    for tab in ("hk", "richmond", "bc", "canada", "finance", "tech", "world", "cyber"):
        st = order([s for s in state["stories"] if s["tab"] == tab])
        c = state["comments"].get(tab)
        ed = f'<p class="edcm"><b>編輯短評（分析）</b>{e(c)}</p>\n' if c else ""
        body = '<div class="cols">\n' + ("".join(article(s, today, arch) for s in st) or "<p>呢版今期未有新聞。</p>") + "</div>\n"
        if tab == "hk":
            body = ('<div class="rsubbar hsubbar" role="tablist"><button type="button" class="rsubtab" data-p="news" aria-selected="true">新聞</button><button type="button" class="rsubtab" data-p="wx" aria-selected="false">天氣</button></div>\n'
                    f'<div class="hsub" data-p="news">{ed}{body}</div>\n<div class="hsub" data-p="wx" hidden>{hkwx(d.get("hk"))}</div>')
        elif tab == "richmond":
            fd = "".join(food_card(f) for f in state["food"]) or "<p>最近兩星期未有餐廳消息。</p>"
            body = ('<div class="rsubbar" role="tablist"><button type="button" class="rsubtab" data-p="news" aria-selected="true">新聞</button><button type="button" class="rsubtab" data-p="wx" aria-selected="false">天氣</button><button type="button" class="rsubtab" data-p="food" aria-selected="false">餐廳</button></div>\n'
                    f'<div class="rsub" data-p="wx" hidden>{rwx(d.get("wx"), d.get("warn") or [], d.get("tide"))}</div>\n<div class="rsub" data-p="food" hidden><div id="food">{fd}</div></div>\n<div class="rsub" data-p="news">{ed}{body}</div>')
        else:
            body = ed + (cyber_top(state) if tab == "cyber" else "") + body
        o.append(f'<section id="{tab}" role="tabpanel" aria-labelledby="t-{tab}" tabindex="0" hidden>\n{body}\n</section>\n')
    return "\n".join(o)


def foot(cfg, state, status, corr, today):
    st = state["stories"]
    c = [x for x in corr if x.get("shown") == today]
    box = (f'<details class="corrbox" id="corr"><summary><h3 style="display:inline">更正（{len(c)}）</h3></summary><ul>' + "".join(f'<li>{e(x["text"])}</li>' for x in c) + "</ul></details>") if c else ""
    by = {}
    for f, items, err in status:
        by.setdefault(TABS.get(f["t"], "餐廳"), []).append(f'{e(f["n"])}（{"讀到 " + str(len(items)) + " 則" if items else "今次讀唔到"}）')
    dl = "".join(f"<dt>{k}</dt><dd>{'、'.join(v)}</dd>" for k, v in by.items())
    one = sum(s["single"] for s in st)
    return (f'{box}<details class="notesall" id="notes"><summary style="cursor:pointer"><h3 style="display:inline;border:0;margin:0;padding:0">備註</h3></summary><h4>點樣製作</h4><p class="note">GitHub Actions 讀取各新聞機構公開嘅 RSS，由 Gemini 揀選、合併同撰寫。程式會刪走來源冇提過嘅數字。Gemini 只讀到 RSS 標題同摘要，冇讀全文。</p>'
            f'<h4>核實標籤</h4><p class="note">「已核實」即係最少兩個獨立機構都有報道；「官方公布」係政府或者官方機構自己發布；其餘係「單一來源」。</p><h4>餐廳</h4><p class="note">最近兩星期嘅消息，冇評分資料。</p></details>\n'
            f'<details class="srcs"><summary>本期掃描來源：共 {len(status)} 項</summary><dl>{dl}<dt>未包括</dt><dd>{"、".join(cfg["blocked"])}（唔准自動讀取或者冇可用 RSS）</dd></dl></details>\n'
            f'<footer><details class="more" style="font-size:13px;text-align:left"><summary style="justify-content:center">核實說明</summary><p>今期刊 {len(st)} 則新聞，其中 {one} 則屬單一來源。</p></details>\n<p>影響程度按住喺 Richmond、關心香港、科技同財經嘅讀者來估計。摘要由 Gemini 根據各新聞機構 RSS 撰寫，可能有錯，詳情以原文為準。</p>\n</footer>')


def page(tpl, cfg, state, d, status, corr, arch, today):
    td = D((d.get("tide") or {}).get("start", today))
    f = {"DATELINE": dateline(today, arch), "WX": wx_line(d.get("wx"), d.get("warn") or []), "LATEST": latest(state["stories"], today) if state["stories"] else "", "LEAD": lead(state["stories"], today, d["market"], state),
         "WATCH": watch(state, today), "SECTIONS": sections(state, d, today, arch), "FOOT": foot(cfg, state, status, corr, today),
         "HOTDATA": json.dumps(state["hot"], ensure_ascii=False).replace("</", "<\\/"), "BASE": cfg["base_url"].rstrip("/") + "/", "TIDEDATE": f"{td.year},{td.month - 1},{td.day}"}
    return re.sub(r"\{\{([A-Z]+)\}\}", lambda m: f[m[1]], tpl)
