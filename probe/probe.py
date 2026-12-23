import json,re,urllib.request,urllib.parse,datetime,html,time
UA={'User-Agent':'kagang-news/1.0 (+https://github.com/ivanyeungtc/kagang-news)'}
def get(u,t=40):
    with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=t) as x: return x.read().decode('utf8','replace')
def tr(n,f):
    print('###',n)
    try: f()
    except Exception as e: print('ERR',e)
def strip(t): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<script.*?</script>|<style.*?</style>|<[^>]+>',' ',t,flags=re.S)))
def nr():
    t=get('https://www2.nrcan.gc.ca/eneene/sources/pripri/prices_bycity_e.cfm?PriceYear=0&ProductID=1&LocationID=2'); s=strip(t); i=s.find('Vancouver'); print(s[i-200:i+500]); print(re.findall(r'<table.*?</table>',t,re.S)[0][:1500] if '<table' in t else 'no table')
def afe():
    print(get('https://www.affordableenergy.ca/robots.txt')[:400]); t=get('https://www.affordableenergy.ca/'); s=strip(t)
    for m in list(re.finditer('Vancouver|Richmond',s))[:6]: print('..',s[max(0,m.start()-150):m.end()+200])
def tide():
    for c in ('07607','07594','07735'):
        r=json.loads(get('https://api-iwls.dfo-mpo.gc.ca/api/v1/stations?code='+c)); print(c,[(x['officialName'],x['id'],x['latitude'],x['longitude'],[s['code'] for s in x['timeSeries']]) for x in r])
        if r:
            a=datetime.datetime.now(datetime.timezone.utc).replace(hour=7,minute=0,second=0,microsecond=0); b=a+datetime.timedelta(days=7); f='%Y-%m-%dT%H:%M:%SZ'
            for k in ('wlp-hilo','wlp'):
                try:
                    d=get(f"https://api-iwls.dfo-mpo.gc.ca/api/v1/stations/{r[0]['id']}/data?time-series-code={k}&from={a.strftime(f)}&to={b.strftime(f)}"+('&resolution=SIXTY_MINUTES' if k=='wlp' else '')); print(k,len(json.loads(d)),d[:300])
                except Exception as e: print(k,e)
def al():
    d=json.loads(get('https://api.weather.gc.ca/collections/weather-alerts/items?f=json&bbox=-123.3,49.0,-122.9,49.3&limit=5'))
    for f in d['features']: print({k:str(v)[:160] for k,v in f['properties'].items()})
def com():
    for q in ('Vancouver City Hall','Citrix headquarters','Hong Kong Legislative Council Complex'):
        for n in range(4):
            r=json.loads(get('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(dict(action='query',format='json',maxlag=5,generator='search',gsrsearch='filetype:bitmap '+q,gsrnamespace=6,gsrlimit=3,prop='imageinfo',iiprop='url|extmetadata|size|mime',iiurlwidth=640))))
            if 'error' in r: print(r['error']['code']); time.sleep(8); continue
            for p in r['query']['pages'].values(): m=p['imageinfo'][0]['extmetadata']; print(p['title'],m.get('LicenseShortName'),m.get('Artist',{}).get('value','')[:80],p['imageinfo'][0].get('thumburl'))
            break
def feeds():
    for u in ('https://rthk.hk/rthk/news/rss/c_expressnews_clocal.xml','https://www.richmond-news.com/rss/local-news','https://globalnews.ca/bc/feed/','https://feeds.bbci.co.uk/news/world/rss.xml','https://www.securityweek.com/feed/','https://dailyhive.com/feed/dished','https://www.info.gov.hk/gia/rss/general_zh.xml'):
        t=get(u); print(u, (re.findall(r'<item[ >].*?</item>',t,re.S) or ['?'])[0][:900]); print()
for n,f in dict(nrcan=nr,afe=afe,tide=tide,alerts=al,commons=com,feeds=feeds).items(): tr(n,f)
