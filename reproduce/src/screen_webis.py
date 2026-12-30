from net import *
import tarfile,collections,re,csv
def stream():
 with tarfile.open('raw/zen/webis0.tar.gz','r|gz') as f:
  for member in f:
   if not member.name.startswith('reviews/')or not member.isfile()or not member.name.endswith('json'):continue
   try:z=json.loads(f.extractfile(member).read())
   except Exception as exc:
    log('webis','Decode warning '+member.name[:55]);raise
   yield z
def scan():
 records=collections.Counter();dates=collections.Counter();keys=collections.Counter();countries=collections.Counter();years=collections.Counter();cities=collections.Counter()
 seen=set();missing=collections.Counter()
 with gzip.open('tmp/webis-candidates.jsonl.gz','wt',encoding='utf8') as out:
  for n,obj in enumerate(stream()):
   loc=obj.get('location')or{}
   keys[tuple(sorted(loc))]+=1
   country=loc.get('country','')
   for r in obj['reviews']:
    countries[country]+=1
    if not r.get('id'):missing['id']+=1;continue
    if r['id']in seen:missing['repeated_id']+=1;continue
    seen.add(r['id'])
    day=r.get('date')or''
    dates[re.sub('[0-9]','0',re.sub('[a-zA-Z]+','T',day))]+=1
    years[day[-4:]]+=1
    if not loc.get('city'):missing['city']+=1
    else:cities[country,loc.get('city')]+=1
    if not country:missing['country']+=1
    if not r.get('text')and not r.get('title'):missing['text']+=1;continue
    content=(r.get('title') or'')+'. '+(r.get('text')or'')
    if not re.search(r'smel|odou?r|stench|stink|stank|stunk|reek|must[yi]|fragran|perfume|aroma|whiff|scent|malo[dó]|muskiness',content,re.I):continue
    records[country]+=1
    out.write(json.dumps(dict(location=loc,id=r['id'],text=content,date=day),ensure_ascii=False)+'\n')
 stats=dict(hotels=n+1,countries=dict(countries),cities=len(cities),unique_id=len(seen),quality=missing,by_year=years,patterns=dates,screened=records)
 Path('tmp/webis_audit.json').write_text(json.dumps(stats,ensure_ascii=False),encoding='utf8')
 log('webis',str((n+1,countries.total(),len(countries),len(seen),missing,dates.most_common(6),records.total(),len(records))))
if __name__=='__main__':
 import gzip
 scan()
