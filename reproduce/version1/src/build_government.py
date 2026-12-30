from core import *
import ontology as ox
def utc_from_civil(d,tz):
 t=ZoneInfo(tz);a=d.replace(tzinfo=t,fold=0);b=d.replace(tzinfo=t,fold=1)
 if a.utcoffset()!=b.utcoffset():return
 return a.astimezone(UTC)
def ny_odor(group,detail):
 s=detail.lower()
 if 'sweet' in s:return 'unknown_sweet'
 if 'sewer' in s or 'sewage' in s:return 'sewage_drain'
 if 'chlorine' in s:return 'chlorine_bleach'
 if 'musty' in s:return 'mould_musty'
 if 'chemical' in s:return 'other_chemical'
 if 'smoke' in s:return 'smoke_burning'
 if 'restaurant' in s:return 'food_preparation'
 if 'nail salon' in s:return 'salon'
 if 'dry clean' in s:return 'dry_cleaning'
 if 'vehicle' in s:return 'traffic_exhaust'
 if 'animal' in s or 'pigeon' in s or 'Animal' in group:return 'animal'
 if 'carting' in s or 'Transfer Station' in group:return 'refuse'
 if 'Water Quality' in group or 'Bottled Water' in group:return 'drinking_water'
 if group in ('Sewer Maintenance','Sewer','Waste Water Treatment Plant','Plant'):return 'sewage_drain'
 if group=='Portable Toilet':return 'toilet_bathroom'
 return 'unspecified'
def nyc():
 for yr in ('old','new'):
  full=RAW/f'nyc/cases_{yr}.csv'
  files=[full] if full.exists() else sorted(RAW.glob('nyc/cases_'+yr+'????.csv'))
  for p in files:
   for x in csv.DictReader(p.open(encoding='utf8',newline='')):
    g=x['complaint_type'];desc=x['descriptor'];extra=x['descriptor_2']
    if 'odor' not in desc.lower():
     assert extra in ['Odor','Unclean Condition/Odor']
     desc=extra
    sub=ny_odor(g,desc)
    if 'taste' in desc.lower():s='odor_or_taste'
    elif '/fumes' in desc.lower() or 'vapors/gases' in desc.lower():s='odor_or_fumes'
    elif 'smoke/' in desc.lower():s='odor_or_smoke'
    elif 'unclean condition' in desc.lower():s='odor_or_unclean'
    else:s='odor_menu'
    r=dict(source_id='nyc311',record_id=rid('nyc',x['unique_key']),observation_type='government_service',country='US',city='New York City',area=x['borough'] if x['borough']!='Unspecified' else None,location_basis='service_site',native_category=g,native_detail=desc,extraction_rule='service_menu',odor_status=s)
    if g=='Indoor Air Quality' or g=='Indoor Sewage':r['perception_location']='indoor'
    if g=='Food Establishment' or 'Restaurant' in desc:r['place_type']='food_service'
    if g=='Mobile Food Vendor':r['place_type']='mobile_food_vendor'
    if g in ('Taxi Complaint','For Hire Vehicle Complaint'):r['place_type']='vehicle'
    if g in ('Water Quality','Bottled Water'):r['place_type']='water_supply'
    if s!='odor_menu':flag(r,'combined_menu')
    d=dt.datetime.fromisoformat(x['created_date'])
    tz='America/New_York';utc=utc_from_civil(d,tz)
    stamp(r,d,tz,'second','service_created',utc)
    if not utc:flag(r,'clock_change_ambiguous')
    coords(r,x['latitude'],x['longitude'],3,(40.42,-74.32,40.97,-73.64))
    yield ox.put(r,[sub])
def canada():
 configs=[('tor','Toronto','America/Toronto','tmp/tor_odor.csv'),('ed','Edmonton','America/Edmonton','raw/ca/ed.csv'),('van','Vancouver','America/Vancouver','raw/ca/van.csv'),('cal','Calgary','America/Edmonton','raw/ca/cal.csv')]
 for k,c,tz,path in configs:
  for i,x in enumerate(csv.DictReader(open(path,encoding='utf-8-sig',newline=''),delimiter=';' if k=='van' else ','),1):
   r=dict(source_id='canada311',observation_type='government_service',country='CA',city=c,extraction_rule='service_menu',odor_status='odor_menu')
   prec='second';utc=None;sub='unspecified'
   if k=='tor':
    d=dt.datetime.fromisoformat(x['created']);menu=x['type'];status=x['status'].strip()
    r.update(area=('Ward '+x['ward']) if x['ward'] else None,location_basis='ward_or_city',record_id=rid(k,x['archive'],x['row'],x['created'],menu))
    sub='sewage_drain' if 'Sewer' in menu else 'refuse'
    flag(r,'no_coordinates')
   elif k=='ed':
    d=dt.datetime.fromisoformat(x['date_created']);menu=x['service_description'];status=x['request_status']
    r.update(area=x['neighbourhood'],location_basis='neighbourhood_center',record_id=rid(k,x['row_id']))
    coords(r,x['nbhd_latitude'],x['nbhd_longitude'],3,(53.2,-114.0,53.9,-113.1))
    flag(r,'area_center')
   elif k=='cal':
    d=dt.datetime.fromisoformat(x['requested_date']);menu=x['service_name'];status=x['status_description']
    r.update(area=x['comm_name'],location_basis='service_site',record_id=rid(k,x['service_request_id']))
    coords(r,x['latitude'],x['longitude'],3,(50.7,-114.4,51.4,-113.7))
    if d.time()==dt.time():prec='day';flag(r,'midnight_treated_as_date')
    if 'Inquiries' in menu:r['odor_status']='odor_inquiry'
   else:
    utc=dt.datetime.fromisoformat(x['service_request_open_timestamp']).astimezone(UTC)
    d=utc.astimezone(ZoneInfo(tz)).replace(tzinfo=None)
    menu=x['service_request_type'];status=x['status']
    r.update(area=x['local_area'],location_basis='service_site',record_id=rid(k,x['service_request_open_timestamp'],x['latitude'],x['longitude'],i))
    coords(r,x['latitude'],x['longitude'],3,(49.17,-123.4,49.4,-122.95))
    sub='sewage_drain'
   if prec=='second' and not utc:utc=utc_from_civil(d,tz)
   if prec=='second' and not utc:flag(r,'clock_change_ambiguous')
   stamp(r,d,tz,prec,'service_created',utc)
   r.update(native_category=menu,verification=status)
   if status.lower()=='cancelled':flag(r,'cancelled_request')
   if d.date()<dt.date(2026,12,30):yield ox.put(r,[sub])
def tp():
 rows=[]
 with open('raw/taipei/annual.csv',encoding='utf-8-sig',newline='') as f:
  for x in csv.DictReader(f):
   val=x['按污染項目別件數/異味污染物[件]'];total=x['總件數[件]'];period=x['統計期']
   assert int(total)>=int(val)>=0
   rows.append(dict(country='TW',city='Taipei',source_id='taipei_stat',year=1911+int(period.rstrip('年')),source_period=period,odor_cases=int(val),all_environmental_cases=int(total),count_unit='cases',time_precision='year'))
 rows.sort(key=lambda r:r['year']);assert [i['year'] for i in rows]==list(range(1991,2026))
 ctocsv(OUT/'statistics/taipei_annual.csv',rows)
 log('build',f'Taipei {len(rows)} years')
if __name__=='__main__':
 tp();export(canada(),'canada311');export(nyc(),'nyc311')

