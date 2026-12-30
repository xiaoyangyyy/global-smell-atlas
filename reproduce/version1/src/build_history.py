"""Odeuropa historical text metadata. Only text fragments with a P7 GeoNames reference,
a matching city name printed near the odor lexeme, and a documented source year.
This is not a measurement of, or an eyewitness report about, conditions in the city."""
from core import *
from ontology import put,find_terms
import zipfile
from functools import lru_cache
BASE=b'<http://data.odeuropa.eu/'
EX=BASE+b'experience/'
FRAG=BASE+b'source/'
GEO=re.compile(rb'<https?://sws\.geonames\.org/([0-9]+)/?>')
UUID=rb'([0-9a-f]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})'
FRAGMENT=re.compile(rb'^<http://data\.odeuropa\.eu/source/'+UUID+rb'/fragment/'+UUID+rb'>')
EXPERIENCE=re.compile(rb'<http://data\.odeuropa\.eu/experience/'+UUID+rb'>')
EXALIAS=re.compile(rb'^<http://data\.odeuropa\.eu/experience/'+UUID+rb'>')
REF_DOC=re.compile(rb'^<http://data\.odeuropa\.eu/source/'+UUID+rb'>')
REF_YEAR=re.compile(rb'^<http://data\.odeuropa\.eu/time/'+UUID+rb'>')
DATE_MADE=re.compile(rb'schema:dateCreated <http://data\.odeuropa\.eu/time/'+UUID+rb'>')
CUES={
'en':r'\b(?:smell(?:s|ing|y|ed)?|odou?rs?|odou?rous|odouriferous|stink(?:s|ing|y)?|stank|stench|stenches|reek(?:ed|ing|s)?|fragrance|aromas?|perfumes?|scent of|f[œoe]+tid|noisome smell)\b',
'fr':r"\b(?:odeurs?|puanteurs?|senteurs?|parfums?|exhalaisons|embaum(?:er|ait|e|aient)|fétid\w*|mauvaises? odeurs?|ar[oô]mes?|puer|pue|sentait (?:bon|mauvais))\b",
'de':r'\b(?:\w*geruch\w*|gerüche\w*|gestank|duft\w*|düfte\w*|riech\w*|stinkt|stanken|stinken\w*|parf[üu]m\w*)\b',
'nl':r'\b(?:\w*geur\w*|stank|stink\w*|reuk\w*|rieken\w*|riekende|parfum\w*)\b',
'it':r'\b(?:odor[ie]|puzz[ao]|puzzava|profum\w*|arom[ai]|fetore|olezzo)\b',
'sl':r'\b(?:smrad\w*|smrd\w*|vonj\w*|dišav\w*|duh po|dišeč\w*)\b'}
CUES={k:re.compile(v,re.I)for k,v in CUES.items()}
AMB={'spring','the valley','nice','orange','bath','brest','reading','mobile','union','rome','austin','victoria','alexandria','florence','tours','poole','douglas','napoleon','liberty','hope','richmond','derby','chester','lincoln','jordan','old town','kingston','richardson','march','lyon','savannah','washington','berkeley','nelson','wellington','boston','stamford','salem','clinton','canton','peterborough','chesterfield','springfield','portsmouth','windsor','leon','hull'}
BAD={'the valley','paradise','city','town','village','street','tobacco','orange','garden','christian','reading','das','victoria','mobile','union','may','march','home','dawn','mountain','nice','hope','earth','port','main','queen','queen city','north','west','east','south','rose','spring','bay','green','church','ham','hill','summer','water','little','mill','van','grasse'}
LEAD=re.compile(r"\b(?:in|at|from|to|of|near|towards?|over|à|d[eiu]|dans|sur|vers|près de|presso|da|sulla|a|von|zu|nach|bei|aus|te|van|v|iz|pri)\s+$",re.I)
# Explicit language variants only for these specific GeoNames references.
ALIAS={
 '2643743':['Londres','Londra','Londen'],'2988507':['Parigi','Parijs'],'3169070':['Rome','Roma','Rom'],
 '3164603':['Venice','Venise','Venedig','Venetië','Venezia'],'3176959':['Florence','Florenz','Firenze'],
 '3165524':['Turin','Torino'],'3173435':['Milan','Milano','Mailand'],'3172394':['Naples','Napoli','Neapel'],
 '5128581':['New York','New-York'],'498817':['St. Petersburg','St Petersburg','Saint-Pétersbourg'],
 '2800866':['Bruxelles','Brüssel','Brussel'],'2950159':['Berlino'],'3117735':['Madrid'],'2761369':['Wien','Vienne','Vienna'],
 '2759794':['Amsterdam'],'2867714':['München','Munich','Monaco di Baviera'],'2886242':['Cologne','Köln','Keulen'],
 '3196359':['Laibach'],'2618425':['Copenhagen','Copenhague','Kopenhagen'],'360630':['Cairo','Caire','Kairo'],
 '264371':['Athènes','Athen','Athens'],'745044':['Constantinople','Constantinopoli','Konstantinopel']}
@lru_cache(maxsize=1)
def gaz():
 cities={};maxpop={}
 with zipfile.ZipFile(RAW/'geo/cities500.zip') as z:
  for s in z.open('cities500.txt'):
   f=s.decode('utf8').split('\t')
   if f[6]!='P' or f[7] in ('PPLX','PPLH','PPLQ','PPLW','PPLR'):continue
   pop=int(f[14])
   if pop<25000 and f[7]!='PPLC':continue
   names=[f[1],f[2]]+ALIAS.get(f[0],[])
   names=list(dict.fromkeys(n for n in names if n and len(n)>=4 and n.casefold() not in BAD))
   if names:
    cities[f[0].encode()]=dict(names=names,city=f[1],population=pop,country=f[8],city_reference_lat=round(float(f[4]),3),city_reference_lon=round(float(f[5]),3))
    for n in names:maxpop[n.casefold()]=max(maxpop.get(n.casefold(),0),pop)
 for v in cities.values():v['names']=[n for n in v['names'] if v['population']==maxpop[n.casefold()]]
 return cities

@lru_cache(maxsize=12000)
def named(sid):return re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(n) for n in gaz()[sid]['names'])+r')(?!\w)',re.I)
def bits(data,subject):
 # Relevant subjects are complete newline-delimited Turtle paragraphs.
 offset=0
 while True:
  k=data.find(b'\n'+subject,offset)
  if k<0:return
  j=data.find(b'\n\n',k+1)
  if j<0:j=len(data)
  yield data[k+1:j]
  offset=j
def docs(raw,need,dates,years):
 for x in bits(raw,BASE+b'time/'):
  w=REF_YEAR.match(x)
  if not w:continue
  d0=re.search(rb'time:hasBeginning "([1][6-9][0-9]{2})"',x)
  d1=re.search(rb'time:hasEnd "([1][6-9][0-9]{2})"',x)
  if d0 and d1 and d0[1]==d1[1] and int(d0[1])<=1920:years[w[1]]=int(d0[1])
 for x in bits(raw,FRAG):
  if b'/fragment/' in x[:104]:continue
  w=REF_DOC.match(x)
  if w and w[1] in need:
   d=DATE_MADE.search(x)
   if d:dates[w[1]]=d[1]
def fulltext(x):
 p=x.find(b'rdf:value "')
 if p<0:return ''
 p+=11
 suffix=x.find(b'"@',p)
 if suffix<0:suffix=x.find(b'" ;',p)
 if suffix<0 or suffix-p>5000:return ''
 return re.sub(r'\s+',' ',x[p:suffix].decode('utf8').replace('\\"','"').replace('\\n',' ')).strip()
def subset(raw,coll,lang,debug=None):
 ge=gaz();records={}
 if b'P7_took_place_at' not in raw or b'geonames.org' not in raw:return
 for x in bits(raw,EX):
  if b'P7_took_place_at' not in x:continue
  w=EXALIAS.match(x)
  if not w:continue
  ids=set(GEO.findall(x.split(b'P7_took_place_at',1)[1].split(b';',1)[0]))
  if len(ids)!=1:continue
  sid=next(iter(ids))
  if sid not in ge or not ge[sid]['names']:continue
  records[w[1]]=sid
 if not records:return
 cue=CUES[lang]
 for x in bits(raw,FRAG):
  ref=FRAGMENT.match(x)
  if not ref or b'P67_refers_to' not in x:continue
  matches=sorted((eid,records[eid])for eid in EXPERIENCE.findall(x) if eid in records)
  if not matches:continue
  if len({k[1] for k in matches})!=1:continue
  eid,sid=matches[0];place=ge[sid]
  sentence=fulltext(x)
  if not sentence:continue
  names=[m for m in named(sid).finditer(sentence) if m[0][0].isupper() and (m[0].casefold() not in AMB or LEAD.search(sentence[max(0,m.start()-18):m.start()]))]
  if not names:continue
  pairs=[]
  for m in cue.finditer(sentence):
   for n in names:
    lo,hi=sorted((m,n),key=lambda v:v.start())
    gap=hi.start()-lo.end()
    if gap>90:continue
    between=sentence[lo.end():hi.start()]
    if re.search(r'[!?;]|\.\s*[A-ZÀ-Ž]',between):continue
    if re.search(r'\b(?:scent of (?:danger|battle|prey|blood)|smell of (?:battle|fear|victory|money|success)|smell a rat|stink (?:pot|bug)|sense of smell|perte de l.od[o]?rat|eau de cologne|parfum de (?:la )?poésie|odor of sanctity|odour of sanctity)\b',sentence[max(0,m.start()-15):m.end()+32],re.I):continue
    pairs.append((gap,n,m))
  if not pairs:continue
  gap,n,m=min(pairs,key=lambda e:e[0])
  frag=ref[2].decode();doc=ref[1].decode()
  sig=rid('txt',textnorm(sentence))
  if debug is not None:debug.append([place['city'],sentence[max(min(n.start(),m.start())-8,0):max(n.end(),m.end())+7]])
  yield dict(mention_id=rid('hist',doc,frag,sid.decode()),collection=coll,language=lang,country=place['country'],city=place['city'],geonames_id=int(sid),city_reference_lat=place['city_reference_lat'],city_reference_lon=place['city_reference_lon'],source_document_id=doc,fragment_id=frag,experience_node_id=eid.decode(),odor_lexeme=m.group(0).lower(),separation_chars=gap,signature=sig)
def process(subdir,files,reader):
 wd=Path('tmp/evidence');wd.mkdir(exist_ok=True,parents=True)
 versions=sorted((p.filename,p.CRC,p.file_size) for p in files)
 key=rid('e',sha(Path('src/build_history.py')),subdir,versions)
 cache=wd/(key+'.json')
 if cache.exists():return json.loads(cache.read_bytes())
 selected=[];samples=[]
 for f in files:
  m=re.fullmatch(r'(en|fr|it|nl|de|sl)[0-9_]+\.ttl',f.filename.split('/')[-1])
  if m:
   selected.extend(subset(reader(f),subdir,m[1],samples))
 dates={};years={};wanted={v['source_document_id'].encode()for v in selected}
 if wanted:
  for f in files:
   if re.fullmatch(r'docs[0-9_]*\.ttl',f.filename.split('/')[-1]):
    docs(reader(f),wanted,dates,years)
 rows=[]
 for x in selected:
  year=years.get(dates.get(x['source_document_id'].encode()))
  if year is None:continue
  x.update(document_year=year,date_basis='document_creation_year',location_basis='city_name_in_text',evidence_type='historical_text_mention')
  rows.append(x)
 if len(selected)>0:
  log('hist',f'{subdir} matched={len(selected)} with source year={len(rows)}')
  Path(f'qa/hist_{subdir}.json').write_text(json.dumps(samples[:240],ensure_ascii=False),encoding='utf8')
 cache.write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 return rows
def collections_in(files):
 c=collections.defaultdict(list)
 for z in files:
  m=re.search(r'/dump/([^/]+)/(?:docs|en|fr|it|nl|de|sl)[0-9_]*\.ttl$',z.filename)
  if m and z.file_size:c[m[1]].append(z)
 return c
def run():
 archive=RAW/'eokg/10709703.zip'
 assert sha(archive)==json.loads(Path(str(archive)+'.source.json').read_bytes())['sha256']
 results=[]
 with zipfile.ZipFile(archive) as z:
  for coll,items in collections_in(z.infolist()).items():
   results.extend(process(coll,items,z.read))
 seen=set();retained=[]
 for x in sorted(results,key=lambda q:(q['document_year'],q['mention_id'])):
  sig=x.pop('signature')
  if sig in seen:continue
  seen.add(sig);retained.append(x)
 assert len(seen)>0 and len(set(t['mention_id'] for t in retained))==len(retained)
 ctocsv(OUT/'history/olfactory_place_mentions.csv',retained)
 log('hist',f'texts with unique normalized fragment={len(seen)} of {len(results)}')
if __name__=='__main__':run()
