from core import *
import pymupdf as fitz
from get_japan import reports
CODES='北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県'.split()
P3=[17,17,16,16,16,17,14,15,15,15,15,15,16,16]
P54=[34,34,90,91,91,92,76,77,74,90,90,90,91,90]
# The embedded font in FY2022 has a nonstandard text map for digits.
dmap=str.maketrans('㻜㻝㻞㻟㻠㻡㻢㻣㻤㻥㻘㻚','0123456789,.')
def norm(t):return re.sub(r'\s','',unicodedata.normalize('NFKC',t)).replace('−','-')
def lines(p):
 words=sorted([((t[1]+t[3])/2,t[0],norm(t[4]),t[2])for t in p.get_text('words') if norm(t[4])])
 out=[]
 for y,x,v,x2 in words:
  if not out or y>out[-1][0]+3:out.append((y,[(x,v,x2)]))
  else:out[-1][1].append((x,v,x2))
 return [(y,sorted(w)) for y,w in out]
def data(p,year,level):
 for y,words in lines(p):
  fields=[v.translate(dmap) if year==2022 else v for x,v,x2 in words]
  ids=[j for j,x in enumerate(fields) if re.fullmatch(r'[0-9][0-9,]*',x)]
  req=9 if level=='local' else 10
  if len(ids)<req-1:continue
  name=''.join(fields[:ids[0]])
  values=[int(fields[j].replace(',','')) for j in ids]
  if year==2022 and len(values)==req-1 and level=='local':
   assert re.fullmatch(r'[0-9,]+[^0-9,]+',fields[-1]) or name=='䚷ィ',(name,fields)
  else:assert len(values)==req,(year,p.number+1,name,fields)
  yield (name,values,p.number+1)
def extract(year):
 d=fitz.open(RAW/'jp'/f'{year}.pdf')
 w=year-2011
 prefs=list(data(d[P3[w]-1],year,'pref'))
 local=[]
 for i in range(P54[w]-1,len(d)):
  p=d[i];head=norm(p.get_text())[:14]
  if year<=2016 and i>={2011:36,2012:36,2013:111,2014:112,2015:112,2016:113}[year]:break
  if i>P54[w]-2 and (year>2016 and not head.startswith('韭㻡㻙㻠' if year==2022 else '表5-4')):break
  local.extend(data(p,year,'local'))
 return prefs,local

def tag(y,level,idx,page):
 f=reports[2024-y]
 return dict(fiscal_year=y,period_start=f'{y}-04-01',period_end=f'{y+1}-03-31',country='JP',prefecture_code=f'JP-{idx+1:02d}',prefecture=CODES[idx],pdf_page=page,table_no='3' if level=='pref' else '5-4',source_url='https://www.env.go.jp/'+('air/akushu/' if f.startswith('h') else 'content/')+f+'.pdf')
def run():
 series={yr:extract(yr) for yr in range(2011,2025)}
 for col in (0,1):
  before,now,after=[series[yr][col] for yr in (2021,2022,2023)]
  # Same national row order and scope in both surrounding editions. FY2022 text glyphs
  # for labels have a broken Unicode map. Numbers are taken entirely from FY2022.
  assert len(before)==len(now)==len(after)
  assert [x[0] for x in before]==[x[0] for x in after]
  cmap={}
  for (code,_,_), (name,_,_) in zip(now,after):
   if len(code)==len(name):
    for a,b in zip(code,name):assert cmap.setdefault(a,b)==b
  assert len(cmap)>=60
  now[:]=[(label,row[1],row[2])for row,(label,_,_)in zip(now,after)]
 geo=collections.defaultdict(set)
 for y in range(2013,2025):
  i=0
  for name,vals,num in series[y][1]:
   if name.endswith('小計'):i+=1
   elif name.endswith(('市','区')):geo[name].add(i)
  assert i==47
 prefrows=[];locals_=[];national=[]
 for year,(pref,loc) in series.items():
  assert [a[0] for a in pref]==CODES+['合計'],(year,[x[0] for x in pref])
  assert loc[-1][0]=='合計'
  for j in range(10):assert sum(x[1][j] for x in pref[:-1])==pref[-1][1][j]
  assert pref[-1][1][8]==loc[-1][1][0]
  rows=[];i=0
  for name,v,pn in loc[:-1]:
   if name.endswith('小計'):
    if year>=2013:
     assert name==CODES[i]+'小計' and v[0]==pref[i][1][8]
     i+=1
    continue
   if year<2013:
    if name in CODES:i=CODES.index(name);level='remainder_excluding_selected'
    else:
     assert name.endswith(('区','市')) and len(geo[name])==1,(year,name,geo[name])
     i=next(iter(geo[name])) # 2011, 2012 report cities in separate blocks
     level='special_ward' if name.endswith('区') else 'city'
   else:
    assert name.endswith(('区','市','(市を除く)','(市・特別区を除く)')),(name,year)
    level='special_ward' if name.endswith('区') else 'city' if name.endswith('市') else 'remainder_excluding_cities_wards'
   row=tag(year,'local',i,pn)
   row.update(unit_level=level,unit_name=name,odor_complaints=v[0],name_method='aligned_2021_2023' if year==2022 else 'pdf_text',scope='selected_municipalities_and_remainders' if year<2013 else 'cities_wards_and_remainders')
   rows.append(row)
  assert len({(r['prefecture'],r['unit_name'])for r in rows})==len(rows)
  for i,(name,v,pn) in enumerate(pref[:-1]):
   row=tag(year,'pref',i,pn)
   c1,c2,c3,c4,c5,c6,c7,c8,count,prev=v
   assert c1+c3==c5 and c2+c4==c6 and c5+c6+c7+c8==count
   local_set=[x for x in rows if x['prefecture']==name]
   byunit=sum(x['odor_complaints'] for x in local_set)
   row.update(odor_complaints=count,business_count=c5+c7,other_count=c6+c8,previous_as_printed=prev,previous_basis='revised_to_occurrence_year' if year==2019 else 'previous_column',local_sum=byunit,local_minus_published=byunit-count,name_method='aligned_2021_2023' if year==2022 else 'pdf_text')
   for x in local_set:x['prefecture_total_discrepancy']=bool(count!=byunit)
   prefrows.append(row)
  locals_.extend(rows)
  nr=tag(year,'pref',0,pref[-1][2]);nr.pop('prefecture');nr.pop('prefecture_code')
  official=pref[-1][1][8];annual=sum(r['odor_complaints']for r in rows)
  nr.update(odor_complaints=official,local_sum=annual,local_minus_published=annual-official,municipal_units=sum(r['unit_level'] in ('city','special_ward') for r in rows))
  national.append(nr)
 gaps=[(v['fiscal_year'],v['prefecture'],v['local_minus_published']) for v in prefrows if v['local_minus_published']]
 assert gaps==[(2012,'大阪府',-21),(2012,'兵庫県',21),(2012,'鳥取県',-6),(2012,'島根県',6),(2019,'東京都',-2)],gaps
 for file,res in [('japan_national_fy',national),('japan_prefectures_fy',prefrows),('japan_local_fy',locals_)]:
  ctocsv(OUT/'statistics'/(file+'.csv'),res);print(file,len(res))
if __name__=='__main__':run()
