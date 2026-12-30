"""Only public 311 fields, excluding addresses and free text; explicit odor menu options."""
from net import *
import csv,re
def get_nyc(nm,id):
 base=f'https://data.cityofnewyork.us/resource/{id}.csv'
 for field in ['descriptor','complaint_type','descriptor_2']:
  get(f'nyc/{nm}_{field}.csv',base,{'$select':field+',count(*) as n','$group':field,'$limit':50000},timeout=260,tries=3,check=tabcheck)
 where=[]
 for field in ['descriptor','complaint_type','descriptor_2']:
  with open(f'raw/nyc/{nm}_{field}.csv',encoding='utf8') as f:
   rows=list(csv.reader(f))[1:]
  vals=[r[0] for r in rows if re.search(r'odou?r|smell|stench|stink',r[0],re.I)]
  if field=='descriptor_2':vals=[v for v in vals if v in ('Odor','Unclean Condition/Odor')]
  if vals:
   where.append(field+' in ('+','.join("'"+v.replace("'","''")+"'" for v in vals)+')')
 common="("+' OR '.join(where)+") and created_date < '2026-12-30T00:00:00.000' and created_date >= '2010-01-01T00:00:00.000'"
 sel='unique_key,created_date,complaint_type,descriptor,descriptor_2,agency,borough,latitude,longitude'
 def fetch(seg,extra):
  k=f'nyc/cases_{nm}{seg}.csv'
  p=get(k,base,{'$select':sel,'$where':common+extra,'$limit':200000},timeout=330,tries=2,check=tabcheck)
  with p.open(encoding='utf8') as f:
   m=sum(1 for _ in csv.DictReader(f))
  log('nyc',f'{nm} {seg} {m}')
  assert 0<m<200000
  return m
 try:ct=fetch('','')
 except Exception as e:
  log('nyc',str(e)[:150]);ct=0
  for year in (range(2010,2020) if nm=='old' else range(2020,2027)):
   ct+=fetch(str(year),f" and created_date >= '{year}-01-01T00:00:00.000' and created_date < '{year+1}-01-01T00:00:00.000'")
 agg=get(f'nyc/count_{nm}.csv',base,{'$select':'count(*) as n','$where':common},timeout=320,tries=2,check=lambda p:int(p.read_text().splitlines()[1].strip('"')))
 log('nyc',f'rows: {ct} count: {agg.read_text()[:30]}')
if __name__=='__main__':
 for nm,id in [('old','76ig-c548'),('new','erm2-nwe9')]:
  try:get_nyc(nm,id)
  except Exception as e:log('nyc',str(e)[:250])

