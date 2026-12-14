import json, urllib.request, datetime
d = json.load(open('themes.json'))
def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return json.load(urllib.request.urlopen(req, timeout=20))
def apply_quote(s, x, mktcap_key):
    over = x.get('overMarketPriceInfo') or {}
    if over.get('overMarketStatus') == 'OPEN' and over.get('overPrice'):
        s['price'] = float(str(over['overPrice']).replace(',', ''))
        s['changeRate'] = float(over.get('fluctuationsRatio', 0))
    else:
        s['price'] = float(str(x.get('closePrice', '0')).replace(',', ''))
        s['changeRate'] = float(x.get('fluctuationsRatio', 0))
    raw = x.get(mktcap_key)
    if raw:
        s['mktCap'] = float(raw)
codes = [s['code'] for t in d['markets']['KR']['themes'] for s in t['stocks']]
data = {}
for i in range(0, len(codes), 20):
    r = fetch('https://polling.finance.naver.com/api/realtime/domestic/stock/' + ','.join(codes[i:i+20]))
    for x in r.get('datas', []):
        data[x['itemCode']] = x
for t in d['markets']['KR']['themes']:
    for s in t['stocks']:
        if data.get(s['code']):
            apply_quote(s, data[s['code']], 'marketValueFullRaw')
    tot = sum(s['mktCap'] for s in t['stocks']); t['mktCap'] = tot
    t['change'] = round(sum(s['mktCap'] * s['changeRate'] for s in t['stocks']) / tot, 2) if tot else 0
ucodes = [s['code'] for t in d['markets']['US']['themes'] for s in t['stocks']]
udata = {}
for suf in ['.O', '.K', '']:
    for i in range(0, len(ucodes), 20):
        try:
            r = fetch('https://polling.finance.naver.com/api/realtime/worldstock/stock/' + ','.join(c + suf for c in ucodes[i:i+20]))
            for x in r.get('datas', []):
                udata[x['symbolCode']] = x
        except Exception:
            pass
for t in d['markets']['US']['themes']:
    for s in t['stocks']:
        if udata.get(s['code']):
            apply_quote(s, udata[s['code']], 'marketValueKrwRaw')
    tot = sum(s['mktCap'] for s in t['stocks']); t['mktCap'] = tot
    t['change'] = round(sum(s['mktCap'] * s['changeRate'] for s in t['stocks']) / tot, 2) if tot else 0
d['updatedAt'] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat()
d['source'] = '네이버 증권 실시간 시세 · 타일 면적 = 테마 대표 종목 시가총액 합계 비례'
json.dump(d, open('themes.json', 'w'), ensure_ascii=False)
print(d['updatedAt'])
for m in ['KR', 'US']:
    ts = sorted(d['markets'][m]['themes'], key=lambda x: -x['mktCap'])
    tot = sum(t['mktCap'] for t in ts)
    print(m, [(t['name'], round(t['mktCap'] / tot * 100, 2), t['change']) for t in ts])
