import json,urllib.request,datetime
d=json.load(open('themes.json'))
def fetch(url):
 req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
 return json.load(urllib.request.urlopen(req,timeout=20))
# KR
codes=[s['code'] for t in d['markets']['KR']['themes'] for s in t['stocks']]
data={}
for i in range(0,len(codes),20):
 r=fetch('https://polling.finance.naver.com/api/realtime/domestic/stock/'+','.join(codes[i:i+20]))
 for x in r.get('datas',[]): data[x['itemCode']]=x
for t in d['markets']['KR']['themes']:
 tot=0;w=0
 for s in t['stocks']:
  x=data.get(s['code'])
  if x:
   s['price']=float(str(x.get('closePrice','0')).replace(',',''))
   s['changeRate']=float(x.get('fluctuationsRatio',0))
  tot+=s['mktCap'];w+=s['mktCap']*s['changeRate']
 t['change']=round(w/tot,2) if tot else 0
# US
ucodes=[s['code'] for t in d['markets']['US']['themes'] for s in t['stocks']]
udata={}
for suf in ['.O','.K','']:
 for i in range(0,len(ucodes),20):
  try:
   r=fetch('https://polling.finance.naver.com/api/realtime/worldstock/stock/'+','.join(c+suf for c in ucodes[i:i+20]))
   for x in r.get('datas',[]): udata[x['symbolCode']]=x
  except Exception: pass
for t in d['markets']['US']['themes']:
 tot=0;w=0
 for s in t['stocks']:
  x=udata.get(s['code'])
  if x:
   s['price']=float(str(x.get('closePrice','0')).replace(',',''))
   s['changeRate']=float(x.get('fluctuationsRatio',0))
  tot+=s['mktCap'];w+=s['mktCap']*s['changeRate']
 t['change']=round(w/tot,2) if tot else 0
d['updatedAt']=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat()
ucodes=[s['code'] for t in d['markets']['US']['themes'] for s in t['stocks']]
udata={}
for suf in ['.O','.K','']:
 for i in range(0,len(ucodes),20):
  try:
   r=fetch('https://polling.finance.naver.com/api/realtime/worldstock/stock/'+','.join(c+suf for c in ucodes[i:i+20]))
   for x in r.get('datas',[]): udata[x['symbolCode']]=x
  except Exception: pass
for t in d['markets']['US']['themes']:
 tot=0;w=0
 for s in t['stocks']:
  x=udata.get(s['code'])
  if x:
   s['price']=float(str(x.get('closePrice','0')).replace(',',''))
   s['changeRate']=float(x.get('fluctuationsRatio',0))
  tot+=s['mktCap'];w+=s['mktCap']*s['changeRate']
 t['change']=round(w/tot,2) if tot else 0
d['updatedAt']=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat()
json.dump(d,open('themes.json','w'),ensure_ascii=False)
print(d['updatedAt'])
