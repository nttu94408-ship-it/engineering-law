import json, io, zipfile, re, hashlib, datetime, urllib.request, urllib.parse, time, unicodedata
from pathlib import Path
from bs4 import BeautifulSoup
BASE=Path(__file__).parent/'site'/'data'
SOURCES={'law':('中文法律','https://law.moj.gov.tw/api/ch/law/json'),'order':('中文命令','https://law.moj.gov.tw/api/ch/order/json'),'nlma':('國土署建築施工規範','https://www.nlma.gov.tw/ch/titlelist/areaah/4740'),'pcc':('工程會施工綱要規範','https://pcic.pcc.gov.tw/pwc-web/service/tec0301')}
RULES=[('施工安全','職業安全|勞動檢查|營造安全|高架作業|起重升降|危險性機械|施工安全|安全衛生'),('工程採購','政府採購|招標|決標|押標金|履約|採購評選|工程款|採購契約'),('消防工程','消防|防火|火災'),('水電工程','自來水|下水道|電業|電氣|用電|電匠|給水|排水|污水|水利'),('建築工程','建築|營造業|技師|室內裝修|公寓大廈|都市計畫|國土計畫|都市更新|住宅|結構'),('工程品質','品質|檢驗|標準法|度量衡|商品檢驗|試驗'),('土木工程','公路|道路|橋梁|隧道|水土保持|工程|土木|混凝土|鋼筋|地質|挖掘|土石|環境影響|廢棄物|空氣污染|噪音')]
def stamp():return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec='seconds')
def load(p, default):
 try:return json.loads(p.read_text())
 except (OSError,ValueError):return default
def save(p,d):
 t=p.with_suffix('.tmp');t.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf-8');t.replace(p)
def get(url):
 req=urllib.request.Request(url,headers={'User-Agent':'EngineeringLawApp/1.0 (public data synchronization)','Accept':'*/*'})
 with urllib.request.urlopen(req,timeout=120) as r:return r.read(100*1024*1024+1)
def parse_laws(raw, key):
 if raw.startswith(b'PK'):
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   names=[n for n in z.namelist() if n.lower().endswith('.json')]
   if len(names)!=1:raise ValueError('JSON archive layout changed')
   raw=z.read(names[0])
 payload=json.loads(raw.decode('utf-8-sig')); laws=payload['Laws']
 if not isinstance(laws,list) or len(laws)<100:raise ValueError('Unexpectedly small legal dataset')
 out=[]
 for l in laws:
  name=l.get('LawName',''); cat=next((c for c,p in RULES if re.search(p,name)),None)
  if not cat:continue
  url=l.get('LawURL','') or ''; match=re.search(r'[?&]pcode=([A-Z0-9]+)',url,re.I)
  code=match.group(1).upper() if match else hashlib.sha256(name.encode()).hexdigest()[:16]
  if match:url='https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode='+code
  else:url='https://law.moj.gov.tw/'
  articles=[{'no':a.get('ArticleNo') or '', 'text':a.get('ArticleContent') or '', 'heading':a.get('ArticleType')=='C'} for a in l.get('LawArticles') or []]
  out.append(dict(id='moj-'+code,name=name,category=cat,kind='法規',source=key,url=url,modified=l.get('LawModifiedDate') or '',effective=l.get('LawEffectiveDate') or '',note=l.get('LawEffectiveNote') or '',abandon=l.get('LawAbandonNote') or '',articles=articles))
 if not out:raise ValueError('No engineering laws matched')
 return out,payload.get('UpdateDate','')
def parse_specs(raw,key,url):
 soup=BeautifulSoup(raw,'html.parser'); rows=[]; seen=set()
 def clean(x):return ' '.join(unicodedata.normalize('NFKC',x).replace('\u200b','').split())
 for tr in soup.select('tr'):
  nodes=tr.find_all(['td','th'],recursive=False)
  cells=[clean(x.get_text(' ',strip=True)) for x in nodes]
  for i,cell in enumerate(cells[:-1]):
   codes=re.findall(r'(?<![0-9A-Z])\d{5}[A-Z]?(?![0-9A-Z])',cell)
   if not codes or len(set(codes))!=1:continue
   code=codes[0]
   # A code cell may repeat the same chapter number for different download formats.
   remainder=re.sub(r'(?<![0-9A-Z])\d{5}[A-Z]?(?![0-9A-Z])','',cell)
   if re.sub(r'[\s*＊第章、,／/()（）]','',remainder):continue
   name=cells[i+1].lstrip('* ').strip()
   if not name or code in seen or not re.search(r'[\u3400-\u9fff]',name):continue
   seen.add(code); prefix=code[:2]; cat={'01':'公共工程','02':'土木工程','03':'土木工程','04':'土木工程','05':'土木工程','07':'裝修工程','08':'裝修工程','09':'裝修工程','13':'消防工程','15':'水電工程','16':'水電工程'}.get(prefix,'公共工程')
   rows.append(dict(id=key+'-'+code,code=code,name=name,category=cat,kind='規範',source=key,url=url,detail='｜'.join(cells[i+2:]),articles=[]))
 if len(rows)<(50 if key=='nlma' else 10):raise ValueError('章節表格資料不足 ('+str(len(rows))+')；可能為動態網站或版型變更')
 date=''
 if key=='nlma':
  matches=re.findall(r'(\d{3}\.\d{1,2}\.\d{1,2})\s*國署建工字[^。\n]{0,80}修訂本署建築施工規範',soup.get_text(' ',strip=True))
  if matches:date=max(matches,key=lambda d:tuple(map(int,d.split('.'))))+'（索引頁修訂公告，非各章版本）'
 return rows,date

def fetch_specs(key,url):
 candidates=[url]
 if key=='nlma':
  candidates.append('https://www.nlma.gov.tw/ch/titlelist/bizupdates/4740')
 else:
  candidates.append(url)
 errors=[]
 for i,candidate in enumerate(candidates):
  if i:time.sleep(5)
  try:
   req=urllib.request.Request(candidate,headers={'User-Agent':'Mozilla/5.0 (compatible; EngineeringLawApp/2.1; public data synchronization)','Accept':'text/html,application/xhtml+xml','Accept-Language':'zh-TW,zh;q=0.9,en;q=0.5'})
   with urllib.request.urlopen(req,timeout=90) as response:
    raw=response.read(15*1024*1024+1)
    if len(raw)>15*1024*1024:raise ValueError('HTML too large')
   return parse_specs(raw,key,candidate)
  except Exception as e:
   errors.append(str(e));print(key,candidate,'FAILED',e,flush=True)
 raise ValueError('；'.join(errors))

def run():
 BASE.mkdir(parents=True,exist_ok=True); manifest=load(BASE/'manifest.json',{'sources':{}}); status=manifest.setdefault('sources',{})
 for key,(label,url) in SOURCES.items():
  old=status.get(key,{}); now=stamp(); path=BASE/(key+'.json'); prev=load(path,[])
  state={**old,'label':label,'url':url,'checked':now}
  try:
   rows,date=parse_laws(get(url),key) if key in ('law','order') else fetch_specs(key,url)
   if len(prev)>0 and len(rows)<len(prev)*.7:raise ValueError('資料量異常下降，保留舊資料')
   digest=hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
   if digest!=old.get('hash') or not path.exists():
    prior={x['id']:x for x in prev}; changed=[{'id':x['id'],'name':x['name'],'type':'新增' if x['id'] not in prior else '內容異動'} for x in rows if prior.get(x['id'])!=x] if prev else []
    removed=[{'id':x['id'],'name':x['name'],'type':'來源移除'} for x in prev if x['id'] not in {r['id'] for r in rows}]
    save(path,rows);state.update(hash=digest,changedAt=now,changes=(changed+removed)[:100])
   state.update(ok=True,lastSuccess=now,upstreamDate=date,count=len(rows),error='')
  except Exception as e:
   state.update(ok=False,error=str(e)[:220]); print(key, 'FAILED', e)
  status[key]=state
 manifest['generatedAt']=stamp();save(BASE/'manifest.json',manifest)
if __name__=='__main__':run()
