"""São Paulo public service menu only. Never retain street names, numbers or postal codes in outputs."""
from core import *
import io
csv.field_size_limit(16*1024*1024)
def clean(x):
 return ' '.join(x.replace('\ufeff','').replace('\0','').strip(' \t"').split())
def asc(x):
 return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',x.casefold()).encode('ascii','ignore').decode())
def getdate(t):
 t=clean(t)
 for fmt in ('%d/%m/%Y','%Y-%m-%d','%d-%m-%Y','%d/%m/%y'):
  try:v=dt.datetime.strptime(t.split()[0],fmt);break
  except (IndexError,ValueError):pass
 else:raise ValueError(t[:30])
 if ' ' in t and ':' in t.split()[1]:
  try:v=dt.datetime.combine(v,dt.time.fromisoformat(t.split()[1]))
  except ValueError:pass
 return v.replace(microsecond=0)
def conv(s):
 q=clean(s).replace(',','.')
 if re.fullmatch(r'-?\d{7,10}',q) and q.lstrip('-')[:2] in ['23','46']:q='-'+q.lstrip('-')[:2]+'.'+q.lstrip('-')[2:]
 return q
def process(p,force=False):
 cache=Path('tmp/sp');cache.mkdir(exist_ok=True)
 meta=cache/(p.stem+'.json')
 if meta.exists() and not force:return
 with p.open('rb') as f:first=f.read(65536)
 try:first.decode('utf-8-sig');enc='utf-8-sig'
 except UnicodeDecodeError:enc='cp1252'
 head=first.splitlines()[0]
 sep=max([';',',','\t'],key=lambda q:head.count(q.encode('ascii')))
 n=0;errors=0;found=[];bad=0
 with p.open(encoding=enc,errors='replace',newline='') as f:
  rr=csv.reader(f,delimiter=sep);hl=next(rr);h=[asc(v) for v in hl]
  def pos(*opt):
   return next((h.index(k) for k in opt if k in h),None)
  menu=[j for j,nam in enumerate(h) if nam in ['especificacaodoassunto','assunto','servico','especificacao','especificacaodoservico','tipodeservico','nomecompletodoservico','servicos','subassunto']]
  date=pos('datadeabertura','dataabertura','dataderegistro','datadecriacao','dataehoradeabertura')
  di=pos('distrito','subprefeitura','prefeituraoperacional');lt=pos('latitude','lat');ln=pos('longitude','long','lng','lon');st=pos('status','statusdasolicitacao','situacao')
  assert len(menu)>0 and date is not None,(p.stem,h[:15])
  filt=re.compile(r'\b(?:cheir\w*|odores?|odor|fedor\w*|fedid\w*|mau[- ]cheiro\w*|mau[- ]?odor|mau[- ]?cheiro)\b',re.I)
  def val(j):return clean(r[j]) if j is not None and j<len(r) else ''
  for j,r in enumerate(rr,1):
   if not r:continue
   n+=1
   if len(r)<max(menu)+1:errors+=1;continue
   m=next((q for q in menu[::-1] if filt.search(r[q])),None)
   if m is None:continue
   try:t=getdate(val(date))
   except Exception:bad+=1;continue
   found.append([j,t.isoformat(),val(m),val(di),val(st),conv(val(lt)),conv(val(ln))])
 assert n>1000
 meta.write_text(json.dumps({'archive':p.stem,'source_rows':n,'short_rows':errors,'bad_dates':bad,'odor_rows':len(found),'fields':h,'items':found},ensure_ascii=False),encoding='utf8')
 log('spparse',f"{p.stem} total {n}, hits {len(found)}, short {errors}, dates {bad}; {collections.Counter(x[2] for x in found).most_common(4)}")
def build():
 from get_saopaulo import archive_catalog
 catalog=archive_catalog()
 archives=sorted(catalog)
 rows=[];counts=[]
 for stem in archives:
  a=Path('tmp/sp',stem+'.json')
  b=Path('tmp/sp_other',stem+'.json')
  js=json.loads(a.read_bytes()) if a.exists() else None
  xls=json.loads(b.read_bytes()) if b.exists() else None
  assert js or xls,('Missing expected period',stem)
  # Where exports coexist use one copy only. Audit on menu and date, not private details.
  def group(arch):
   return collections.Counter((i[1][:10],i[2])for i in arch['items'])
  compare=None
  if js and xls:
   compare=group(js)==group(xls)
   print('Comparison',stem,js['source_rows'],xls['source_rows'],js['odor_rows'],xls['odor_rows'],compare,flush=True)
  use_excel=xls and (not js or (stem in ['2024_TRI2','2020_TRI4'] and xls['source_rows']>=js['source_rows']))
  selected=xls if use_excel else js
  info={k:selected[k] for k in ['archive','source_rows','short_rows','bad_dates','odor_rows']}
  items=selected['items']
  raw=RAW/f'sp/{stem}.csv'
  size=raw.stat().st_size if raw.exists() else None
  ref=catalog[stem].get('size')
  info.update(chosen_format='xlsx' if use_excel else 'csv',catalog_csv_bytes=ref,received_csv_bytes=size,
   csv_rows=js['source_rows'] if js else None,xlsx_rows=xls['source_rows'] if xls else None,
   csv_odor_rows=js['odor_rows'] if js else None,xlsx_odor_rows=xls['odor_rows'] if xls else None,
   same_odor_menu_by_day=compare,at_sheet_limit=selected['source_rows']==1048575,
   first_odor_request=min((v[1][:10] for v in items),default=None),last_odor_request=max((v[1][:10] for v in items),default=None))
  counts.append(info)
  for j,t,menu,district,st,la,lo in items:
   when=dt.datetime.fromisoformat(t);tz='America/Sao_Paulo'
   prec='day' if when.time()==dt.time() else 'second'
   r=dict(source_id='sp156',record_id=rid('sp',stem,j,t,menu),observation_type='government_service',country='BR',city='São Paulo',area=district or None,location_basis='service_site',verification=st or None,native_category=menu,odor_status='odor_menu',extraction_rule='service_menu',odor_category='unspecified',odor_subcategory='unspecified')
   if 'alimento' in menu.casefold():
    r.update(odor_category='food',odor_subcategory='food_other')
    flag(r,'food_item_odor')
   elif menu.startswith('Vazamento/'):
    r.update(odor_status='odor_or_fumes')
    flag(r,'combined_menu')
   if info['at_sheet_limit']:flag(r,'sheet_row_limit')
   if prec=='second':
    from build_government import utc_from_civil
    utc=utc_from_civil(when,tz)
   else:utc=None
   stamp(r,when,tz,prec,'service_created',utc)
   coords(r,la,lo,2,(-24.05,-46.86,-23.32,-46.33))
   if r.get('latitude') is None:r['location_basis']='district_or_city'
   if str(st).casefold().startswith('cancel'):flag(r,'cancelled_request')
   period=int(stem.split('_')[1][-1]);block={'TRI':3,'BIM':2,'SEM':6}[stem.split('_')[1][:3]]
   if when.year!=int(stem[:4]) or (when.month-1)//block+1!=period:flag(r,'outside_file_period')
   if when.date()>=dt.date(2026,12,30):continue
   rows.append(r)
 ctocsv(OUT/'metadata/sp156_archives.csv',counts)
 return rows
if __name__=='__main__':
 for p in sorted(RAW.glob('sp/*.csv')):
  if not Path(str(p)+'.source.json').exists():continue
  process(p,force='force' in sys.argv)
 if 'final' in sys.argv:export(build(),'sp156')
