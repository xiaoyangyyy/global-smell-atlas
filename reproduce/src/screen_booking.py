from net import *
import csv,collections,gzip,html,unicodedata

def run():
 info=[];months=collections.Counter()
 seen=set();dup=collections.Counter();country=collections.Counter()
 candidates=0
 with gzip.open('tmp/book_candidates.jsonl.gz','wt',encoding='utf8')as out:
  for k in ('train','val'):
   n=0
   with open('raw/booking/'+k+'.csv',encoding='utf8',newline='')as f:
    for pos,r in enumerate(csv.DictReader(f)):
     n+=1
     parts=[(r[z]or'').strip()for z in ('review_title','review_positive','review_negative')]
     code=r['accommodation_country'].strip()
     month=r['month']
     if not any(parts):
      dup[(code,'blank')]+=1;continue
     sig=hashlib.blake2b(('\x1f'.join([code,r['accommodation_id'],month]+[' '.join(v.casefold().split())for v in parts])).encode('utf8'),digest_size=16).digest()
     if sig in seen:dup[(code,'repeat')]+=1;continue
     seen.add(sig);country[code]+=1;months[code,month]+=1
     text='. '.join(parts)
     if not re.search(r"smel|smel[tl]|odou?r|stench|stink|stank|stunk|reek|must[yi]|fragran|perfume|aroma|whiff|scent|malo[dó]|muskiness",text,re.I):continue
     candidates+=1
     out.write(json.dumps([sig.hex(),code,month,r['accommodation_type'],r['location_is_ski'],r['location_is_beach'],r['location_is_city_center'],k,pos,parts],ensure_ascii=False)+'\n')
   log('bscan',f'{k} {n}')
   info.append([k,n])
 obj={'countries':dict(country),'n':info,'months':[[a,b,n]for (a,b),n in months.items()],'exclusions':[[a,b,n]for(a,b),n in dup.items()],'screened':candidates}
 Path('tmp/booking.json').write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
 log('bscan',f'{country.total()} eligible {candidates} candidates {len(country)} regions {dup.total()} repeat or blank')
if __name__=='__main__':run()
