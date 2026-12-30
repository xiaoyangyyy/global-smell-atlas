"""Stream original SP156 XML shared strings and request sheet only. No address text is exported."""
from build_saopaulo import *
import zipfile,xml.etree.ElementTree as E
from lxml import etree as ET
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
def streamrows(f):
 buf=b''
 while True:
  new=f.read(2**20)
  if not new:break
  rr=(buf+new).split(b'</row>');buf=rr.pop()
  for row in rr:
   q=row.find(b'<row ')
   assert q>=0
   yield row[q:]+b'</row>'
def read_alt(p,force=False):
 out=Path('tmp/sp_other');out.mkdir(exist_ok=True)
 meta=out/(p.stem+'.json')
 if meta.exists() and not force:return
 with zipfile.ZipFile(p) as z:
  book=z.read('xl/workbook.xml').decode('utf8')
  print(p.stem,re.findall('<sheet name="(.*?)"',book),flush=True)
  assert 'date1904="1"' not in book
  # Only the primary requests sheet is needed. Secondary sheets are surveys.
  strings=[]
  with z.open('xl/sharedStrings.xml') as f:
   for _,e in ET.iterparse(f,events=('end',),tag=NS+'si',load_dtd=False,no_network=True,resolve_entities=False):
    strings.append(''.join(a.text or '' for a in e.iter(NS+'t')))
    e.clear()
    while e.getprevious() is not None:del e.getparent()[0]
  filt=re.compile(r'\b(?:cheir\w*|odores?|odor|fedor\w*|fedid\w*|mau[- ]cheiro\w*|mau[- ]?odor|mau[- ]?cheiro)\b',re.I)
  ids=[str(i).encode()for i,s in enumerate(strings)if filt.search(s)]
  assert ids
  match=re.compile(rb'<v>(?:'+b'|'.join(ids)+rb')</v>')
  def readrow(b):
   row=E.fromstring(b'<root xmlns:x14ac="urn:x14ac" xmlns:xr="urn:xr" xmlns:mc="urn:mc">'+b+b'</root>')[0]
   a={}
   for c in row.findall('c'):
    col=re.match(r'([A-Z]+)',c.get('r'))[1];v=c.findtext('v','')
    if c.get('t')=='s':v=strings[int(v)]
    if c.get('t')=='inlineStr':v=''.join(c.itertext())
    a[col]=clean(v)
   return int(row.get('r')),a
  with z.open('xl/worksheets/sheet1.xml')as f:
   rows=streamrows(f)
   i,head=readrow(next(rows));assert i==1
   h={asc(v):k for k,v in head.items()}
   print(p.stem,list(h),flush=True)
   def col(*names):return next((h[v] for v in names if v in h),None)
   date=col('datadeabertura','dataabertura','dataderegistro','datadecriacao','dataehoradeabertura')
   menu=[c for c in (col('servico','servicos','tipodeservico','especificacaodoassunto','servicorealizado'),col('assunto')) if c]
   assert date and len(menu)>=2
   di=col('distrito','subprefeitura','prefeituraoperacional')
   lt=col('latitude','lat');ln=col('longitude','long','lng','lon');st=col('status','statusdasolicitacao','situacao')
   n=bad=0;found=[]
   for b in rows:
    if b'<v>' not in b and b'<is>' not in b:continue
    n+=1
    if not match.search(b) and b'inlineStr' not in b:continue
    i,r=readrow(b)
    val=lambda c:r.get(c,'')
    m=next((q for q in menu if filt.search(val(q))),None)
    if m is None:continue
    try:
     v=val(date)
     if re.fullmatch('[0-9]{5}(?:\\.[0-9]+)?',v):t=dt.datetime(1899,12,30)+dt.timedelta(seconds=round(float(v)*86400))
     else:t=getdate(v)
    except Exception:bad+=1;continue
    found.append([i-1,t.isoformat(),val(m),val(di),val(st),conv(val(lt)),conv(val(ln))])
  assert len(found)>0 and n>1000 and bad==0
  meta.write_text(json.dumps({'archive':p.stem,'source_rows':n,'short_rows':0,'bad_dates':bad,'odor_rows':len(found),'fields':list(h),'items':found},ensure_ascii=False),encoding='utf8')
  log('spotherparse',f"{p.stem} total {n}, hits {len(found)}, dates {bad}; {collections.Counter(x[2] for x in found).most_common(4)}")
if __name__=='__main__':
 for p in sorted(RAW.glob('sp_xlsx/*.xlsx')):
  if not Path(str(p)+'.source.json').exists():continue
  read_alt(p,'force' in sys.argv)

