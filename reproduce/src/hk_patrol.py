"""SENTX official query returns one checkpoint per row. HATS uses a 3-person panel per site-visit.
Missing readings stay in the site register only. No geographic coordinates are imputed.
"""
from common_world import *
from get_sent import pages,html
from collections import Counter
patrol=OUT/'patrols'
patrol.mkdir(exist_ok=True)
TAX={i['odor_subcategory']:i['odor_category']for i in loadrows(V1/'metadata/odor_taxonomy.csv')}
TAX.update(below_detection='absence',sewage_or_urine='sanitation')
def one(k,st,date,clock,level,category,native,status,typ,detail=None):
 stamp_at=dt.datetime.fromisoformat(date+('T'+clock if clock else ''))
 r=dict(source_id=k,record_id=rid('hkp',k,st,date,clock),observation_type='odor_patrol',country='HK',city='Hong Kong',
  area=st,place_type=typ,location_basis='patrol_checkpoint',perception_location='outdoor',
  odor_status=status,odor_category=TAX[category],odor_subcategory=category,intensity=level,intensity_scale='sentx_0_4' if k=='hk_sentx'else'hats_panel_0_4',
  extraction_rule='patrol_reading'if k=='hk_sentx'else'patrol_panel',native_category=native,native_detail=detail)
 tz='Asia/Hong_Kong'
 stamp(r,stamp_at,tz,'minute' if clock else 'day','patrol_visit',stamp_at.replace(tzinfo=ZoneInfo(tz)).astimezone(UTC) if clock else None,True)
 flag(r,'no_coordinates')
 return r
MEANINGS={
 'oil_petroleum':'diesel|oil|oil smell',
 'vegetation':'grassy|grass|grass smell|grassy smell|woody',
 'refuse':'waste smell|waste|rubbish|tipping area',
 'other_chemical':'acidic|acidic gas|acidic fume',
 'sludge_leachate':'leachate|leachate smell|sludge',
 'earth_rain':'soil|earthy|soil smell',
 'mould_musty':'musty smell|musty',
 'traffic_exhaust':'exhaust gas|gas exhaust|vehicle exhaust|exhaust|car engine smell',
 'gas':'town gas|town gas smell|towngas|gas (pungent)|biogas|landfill gas|fuel gas',
 'decay':'decayed grass|dead body','carrion':'dead mouse',
 'fresh_paint':'paint smell|paint|painitng smell','food_preparation':'cooking smell',
 'ammonia':'ammonia|ammonia (waste smell)','fecal':'faeces','sewage_drain':'sewage',
 'other':'fragrance|glassy|sediment|organic smell|welding'}
LOOK={w:k for k,ws in MEANINGS.items()for w in ws.split('|')}
def sentx():
 rows=[];obs=[];key=set();nper=[]
 for y in range(2021,2027):
  fs=sorted((RAW/'sent').glob(f'odor_{y}*.html'))
  check=0
  for ip,p in enumerate(fs,1):
   doc=html.fromstring(p.read_bytes())
   n,np,lo,hi=pages(doc)
   assert np==len(fs) and lo==check+1
   link=js(str(p)+'.source.json')['requested']
   cells=doc.xpath('//tr[td]');assert len(cells)==hi-lo+1
   for j,tr in enumerate(cells,lo):
    check+=1
    day,weather,st,time,ws,wd,v,category,potential=[' '.join(t.text_content().split())for t in tr.xpath('./td')]
    if time!='N/A':time=time.zfill(5)
    assert day[:4]==str(y)and day<='2026-12-29'and re.fullmatch('OP([1-9]|1[0-7])',st)
    assert (day,st,time)not in key
    key.add((day,st,time))
    level=None if v=='N/A'else int(v)
    code=None
    label=category if category!='N/A'else None
    suspect=potential if potential!='N/A'else None
    if level is not None:
     assert 0<=level<=4 and time!='N/A'
     code=LOOK[label.lower()] if label else('below_detection'if level==0 else 'unspecified')
     status='patrol_detected' if level else ('patrol_conflict'if label else'patrol_below_threshold')
     r=one('hk_sentx',st,day,time,level,code,label,status,'landfill_boundary',suspect)
     if level==0 and label:flag(r,'scale_presence_disagree')
     if label=='Ammonia (Waste smell)':r['additional_odors']='refuse'
     if not label and level>0:flag(r,'descriptor_missing')
     obs.append(r)
    a=day+'T'+time if time!='N/A'else None
    freq='initial'if day<'2022-02-10'else 'weekly' if day<'2022-06-28'else 'monthly'
    rows.append(dict(record_id=r['record_id']if level is not None else None,station=st,local_date=day,local_time=time if a else None,
     intensity_0_4=level,odor_status=r['odor_status']if level is not None else 'missing_reading',odor_subcategory=code,
     weather=weather,wind_speed_m_s=float(ws)if ws not in ('N/A','NA')else None,wind_direction=wd if wd not in ('N/A','NA')else None,
     reported_label=label,possible_source=suspect,reported_schedule_period=freq,source_year=y,source_page=ip,source_position=j,source_url=link))
  assert check==n
  nper.append(n)
 assert nper==[1296,1437,204,204,204,187]and len(rows)==3532 and len(obs)==3487
 ctocsv(patrol/'hk_sentx.csv',rows)
 export(obs,'hk_sentx')
 print('sentx',Counter(i['odor_status']for i in rows))
 return obs
def hats():
 panel=js('src/hk_hats_table31.json')
 vx={(r['report'],r['station']):r for r in loadrows('src/hk_hats_appendix.csv')}
 assert len(vx)==216
 rows=[];obs=[];docs=[]
 for q in panel['visits']:
  k=q['ref'];day=q['date'];assert len(q['ratings'])==36
  docs.append(dict(reference=k,patrol_date=day,station_count=36,readings=108,source_table='3.1',source_url=q['url'],
    transcribed_appendix=sum(1 for a,b in vx if a==k and vx[a,b]['duplicate']=='0')))
  for st,val in zip(panel['stations'],q['ratings'],strict=True):
   v=val.rstrip('#@')
   assert len(v)in (3,4) and all(a in '01234'for a in v)
   levels=[int(a)for a in v[:3]];reported=int(v[3])if len(v)>3 else None
   if reported is not None:assert round(sum(levels)/3)==reported
   tag=val[len(v):]
   vxrow=vx.get((k,st),{})
   extra=vxrow.get('ratings','')
   conflict=bool(extra and extra!=v[:3])
   diverge=min(levels)!=max(levels)
   heard=any(levels)
   cat='sewage_or_urine'if '#'in tag else'refuse'if '@'in tag else 'unspecified'if heard else'below_detection'
   if conflict:cat='unspecified'
   code='patrol_conflict'if conflict else 'patrol_mixed_panel'if heard and 0 in levels else'patrol_detected' if heard else 'patrol_below_threshold'
   r=one('hk_hats',st,day,vxrow.get('local_time') or None,None if diverge or conflict else levels[0],cat,tag or None,code,
     'receptor_station'if st.startswith('OM_')else'wastewater_boundary')
   if tag=='#@'and not conflict:r['additional_odors']='refuse'
   if diverge:flag(r,'panel_disagreement')
   if conflict:flag(r,'appendix_disagreement')
   if vxrow.get('duplicate')=='1':flag(r,'multiple_field_entries')
   wd=vxrow.get('direction_raw')
   if wd=='0:00':flag(r,'wind_direction_invalid')
   if wd in ('0:00','-',''):wd=None
   wind=vxrow.get('wind_m_s')or None
   if wind:assert re.fullmatch(r'<?[0-9.]+',wind)
   row=dict(record_id=r['record_id'],station=st,local_date=day,local_time=vxrow.get('local_time'),rating_1=levels[0],rating_2=levels[1],rating_3=levels[2],
    reported_mean_int=reported,n_detected=sum(1 for a in levels if a>0),panel_disagreement=diverge,table_symbol=tag or None,
    odor_status=code,weather=vxrow.get('weather'),temperature_c=vxrow.get('temperature_c'),relative_humidity_pct=vxrow.get('relative_humidity_pct'),
    wind_m_s=float(wind)if wind and not wind.startswith('<')else None,wind_below_m_s=float(wind[1:])if wind and wind.startswith('<')else None,wind_direction=wd,
    appendix_1=extra[0]if extra else None,appendix_2=extra[1]if extra else None,appendix_3=extra[2]if extra else None,
    appendix_check='conflict'if conflict else'confirmation'if extra else'multiple_rows'if vxrow else 'not_extracted',
    appendix_page=vxrow.get('appendix_page_no'),report_reference=k,source_table='3.1',source_url=q['url'])
   rows.append(row);obs.append(r)
 assert len(rows)==468 and len(set((r['local_date'],r['station'])for r in rows))==len(rows)
 assert sum(r['appendix_check']=='conflict'for r in rows)==2 and sum(r['panel_disagreement']for r in rows)==25
 ctocsv(patrol/'hk_hats.csv',rows);ctocsv(patrol/'hk_hats_sources.csv',docs)
 export(obs,'hk_hats')
 print('hats',Counter(r['odor_status']for r in rows),Counter(x['appendix_check']for x in rows))
 return obs
if __name__=='__main__':
 obs=sentx()+hats()
 print('all',len(obs),sum(bool(i.get('record_time'))for i in obs))
 db=conn(False,230)
 write_query(db,patrol/'by_source_month.csv',"""select source_id,strftime(record_date,'%Y-%m') as year_month,count(*)station_visits,
 count(distinct record_date)as days,count(distinct area)as stations,count(hour)as timed_n,countif(odor_status='patrol_detected')as detected,
 countif(odor_status='patrol_below_threshold')as below_threshold,countif(odor_status='patrol_mixed_panel')as mixed_panel,
 countif(odor_status='patrol_conflict')as conflicting_records,count(intensity)as with_unambiguous_level
 from 'release/observations/hk_*.parquet'group by 1,2 order by 1,2""")
 db.close()
