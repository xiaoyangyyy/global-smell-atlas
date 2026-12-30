from core import *
import duckdb
from ontology import put
def timed(r,s,tz):
 d=dt.datetime.fromisoformat(s)
 loc=ZoneInfo(tz)
 a=d.replace(tzinfo=loc,fold=0);b=d.replace(tzinfo=loc,fold=1)
 if a.utcoffset()!=b.utcoffset():
  flag(r,'clock_change_ambiguous');u=None
 else:u=a.astimezone(UTC)
 if d.hour==d.minute==d.second==0:
  flag(r,'midnight_treated_as_date');grade='day';u=None
 else:grade='second'
 stamp(r,d,tz,grade,'service_created',u)
def amsterdam():
 a=list(csv.DictReader((RAW/'nl/amsterdam.csv').open(encoding='utf-8-sig',newline='')))
 assert len(a)==len({v['id']for v in a})==json.loads((RAW/'nl/amsterdam_meta.json').read_bytes())['page']['totalElements']
 refs=[]
 for v in a:
  menu=v['subcategorie']
  assert menu in ('Stankoverlast','Stank- / geluidsoverlast')
  clear=menu=='Stankoverlast'
  r=dict(source_id='amsterdam_mor',record_id=rid('ams',v['id']),country='NL',city='Amsterdam',area=v['gbdStadsdeelNaam']or None,observation_type='government_service',
      location_basis='service_display_point',native_category=v['hoofdcategorie'],native_detail=menu,verification=v['externeStatus']or None,odor_status='odor_menu' if clear else 'odor_or_noise',extraction_rule='service_menu')
  if not clear:flag(r,'combined_menu')
  if v['meldingSoort'] in ('Deelmelding','Hoofdmelding'):flag(r,'split_ticket')
  coords(r,v['latitudeVisualisatie'],v['longitudeVisualisatie'],3,(52.2,4.6,52.5,5.2))
  if r.get('latitude')is None:r['location_basis']='district_or_city'
  times=[dt.datetime.fromisoformat(v['datum'+m]+'T'+v['tijdstip'+m])for m in ('Melding','Overlast')]
  d,e=times
  assert d.date()<=dt.date(2026,12,29)
  # These are local clock columns without a declared zone. Retain both clocks and never impute an event.
  stamp(r,d,None,'second','service_created');flag(r,'zone_unspecified');flag(r,'separate_nuisance_clock')
  note='same_as_created'if e==d else 'after_created'if e>d else 'midnight'if e.hour==e.minute==e.second==0 else 'prior_clock'
  refs.append(dict(record_id=r['record_id'],created_as_printed=d.isoformat(),nuisance_as_printed=e.isoformat(),relation=note,request_type=v['meldingType'],record_kind=v['meldingSoort']))
  yield put(r,['unknown_foul']if clear else[])
 ctocsv(OUT/'metadata/amsterdam_clocks.csv',refs)
def montreal():
 x={};used=set()
 for number in [0,1,3,4]:
  a=json.loads((RAW/f'montreal/part{number}.json').read_bytes())['result']
  assert len(a['records'])==a['total']
  x[number]=a['records']
 year16=lambda i:set((v['DDS_DATE_CREATION'],v['NATURE'],v['ACTI_NOM'].lstrip('*'))for v in x[i]if v['DDS_DATE_CREATION'][:4]=='2016')
 assert year16(3)==year16(4)and len(year16(3))==69
 for n in [3,4,1,0]:
  for v in x[n]:
   when=v['DDS_DATE_CREATION']
   if n==3 and when[:4]=='2016':continue
   if when[:10]>'2026-12-29':continue
   val=v['ACTI_NOM'];assert 'odeur'in val.lower()
   info=v['NATURE']=='Information';mixed='goût'in val or 'Gout'in val
   ident=v.get('ID_UNIQUE')
   if ident:
    assert ident not in used;used.add(ident)
    uid=rid('mtl',ident)
   else:
    uid=rid('mtli',n,when,v['NATURE'],val,v['ARRONDISSEMENT'],v.get('LOC_LAT'),v.get('LOC_LONG'))
    if uid in used:continue
    used.add(uid)
   r=dict(record_id=uid,source_id='montreal311',country='CA',city='Montréal',area=v.get('ARRONDISSEMENT')or None,location_basis='service_site',observation_type='government_service',
    odor_status='odor_or_taste' if mixed else 'odor_inquiry' if info else 'odor_menu',native_category=v['NATURE'],native_detail=val,
    verification=v.get('DERNIER_STATUT')or None,extraction_rule='service_menu')
   if mixed:flag(r,'combined_menu')
   if info:flag(r,'information_request')
   if not ident:flag(r,'request_without_key')
   if r['verification']in('Annulée','Supprimée'):flag(r,'cancelled_request')
   timed(r,when,'America/Toronto')
   coords(r,v.get('LOC_LAT'),v.get('LOC_LONG'),3,(45.3,-74.1,45.8,-73.3))
   if not r.get('latitude'):r['location_basis']='district_or_city'
   terms=['drinking_water']if mixed else['sewage_drain']if "égout" in val or 'Puisard'in val else['unknown_foul']if 'désagréable'in val else[]
   yield put(r,terms)
def blr():
 f=RAW/'in/bbmp.parquet'
 if not f.exists():get('in/bbmp.parquet','https://raw.githubusercontent.com/Vonter/bbmp-citizen-grievances/main/data/citizen-grievances.parquet',timeout=180)
 q="""select "Complaint ID","Category","Sub Category","Grievance Date","Ward Name","Grievance Status",sha256("Staff Remarks") s
 from 'raw/in/bbmp.parquet' where regexp_matches(lower("Staff Remarks"),'odour|smell|odor|stench|stink|olfact|foul smell|ವಾಸನೆ|ದುರ್ವಾಸ|vasane|badbu') order by 4,1"""
 labels={r['remark_hash']:r['label']for r in csv.DictReader(Path('src/blr_check.csv').open(encoding='utf-8-sig'))}
 db=duckdb.connect(config={'threads':1,'memory_limit':'280MB'})
 rr=db.sql(q).fetchall();assert {t[-1]for t in rr}==set(labels)
 assert len(rr)==55;db.close()
 for key,category,sub,d,ward,status,signature in rr:
  code=labels[signature]
  if code=='skip':continue
  r=dict(record_id=rid('blr',key),source_id='bbmp_sahaaya',country='IN',city='Bengaluru',area=ward or None,location_basis='ward_or_city',observation_type='government_service',native_category=category,native_detail=sub,verification=status or None,odor_status='followup_mention',extraction_rule='response_context_reviewed')
  flag(r,'no_coordinates');flag(r,'staff_text_only')
  stamp(r,d,'Asia/Kolkata','minute','service_created',d.replace(tzinfo=ZoneInfo('Asia/Kolkata')).astimezone(UTC))
  yield put(r,[code])
if __name__=='__main__':
 for func,src in [(amsterdam,'amsterdam_mor'),(montreal,'montreal311'),(blr,'bbmp_sahaaya')]:export(func(),src)
