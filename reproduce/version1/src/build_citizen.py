from core import *
from spatial import locate,zone
import ontology as ox
def cmu():
 regs=json.loads((RAW/'cmu/regions.json').read_bytes())
 zips={zipc:g for g in regs for zipc in json.loads((RAW/('cmu/region%d.json'%g['id'])).read_bytes())}
 zones={1:'America/New_York',2:'America/Kentucky/Louisville',3:'America/Los_Angeles',4:'America/Los_Angeles',5:'America/New_York'}
 years={}
 for p in sorted(RAW.glob('cmu/20??.json')):
  vals=json.loads(p.read_bytes())
  if not vals:continue
  locate(vals)
  for v in vals:
   v['sig']=rid('cmu',v['observed_at'],v['smell_value'],v['zipcode'],textnorm(v['smell_description']),v.get('latitude'),v.get('longitude'))
  allids=collections.Counter(v['sig'] for v in vals)
  counter=collections.Counter()
  for v in vals:
   dtutc=dt.datetime.fromtimestamp(v['observed_at'],UTC)
   reg=zips.get(v['zipcode'])
   desc=textnorm(v['smell_description'])
   rec=dupekey(v['sig'],counter)
   r=dict(record_id=rec,source_id='cmu',observation_type='citizen_report',country=v['country'],city=v['city'],area=reg['name'] if reg else v.get('state'),location_basis='offset_point_'+v['geo_rule'],intensity=v['smell_value'],intensity_scale='cmu_1_5',odor_status='reported',extraction_rule='app_scale')
   addflag(r,allids,v['sig'])
   if reg and v['country']=='US':tz=ZoneInfo(zones[reg['id']])
   else:tz=zone(round(v['latitude'],3),round(v['longitude'],3))
   coords(r,v['latitude'],v['longitude'],3)
   if tz:stamp(r,dtutc.astimezone(tz),tz.key,'second','app_observed',dtutc,True)
   else:
    stamp(r,dtutc,'UTC','second','app_observed',dtutc,True)
    flag(r,'utc_clock_only');r['time_of_day']=None
   if reg and v['country']!='US':
    r['area']=None;flag(r,'region_point_mismatch')
   if not v['country']:flag(r,'unresolved_country')
   if re.search(r'\b(?:test(?:ing)? (?:the |this )?(?:app|report|system)|just (?:a )?test(?:ing)?|this is a test|test smell)\b|^test[!.\d ]*$',desc):
    flag(r,'possible_test')
   if r['intensity']==1:r['odor_status']='lowest_rating'
   if not desc:
    yield ox.put(r,[]);continue
   r['extraction_rule']='app_description_lexicon'
   inside=bool(re.search(r"\b(?:indoors?|inside (?:our |the |my |a )?(?:home|apartment|house|school|building|car|office|store|workplace|room)|smell (?:it )?(?:from )?inside\b|in (?:our|my) (?:house|home|bedroom|car|office|apartment))\b",desc))
   outside=bool(re.search(r"\b(?:outdoors?|while (?:walking|running|jogging|biking)|(?:was|went|walked|stepped|standing|working|sitting|going|i'm|coming|ran|i am) outside|(?:on|in) (?:our|my|the) (?:porch|patio|deck|yard|balcony|backyard|park|street))\b",desc))
   if inside!=outside:r['perception_location']='indoor' if inside else 'outdoor'
   if inside and outside:flag(r,'multiple_settings')
   if re.fullmatch(r"(?:no(?: (?:bad|noticeable|detectable|discernible|unusual|particular|real|pollution))? (?:smell|odou?r|stench)s?(?: (?:today|now|here|at all|this morning|tonight|outside))?|nothing|none|smells? (?:fine|normal)|clean (?:fresh )?air|fresh air|i (?:don'?t|can'?t) smell anything)[.! ]*",desc) and v['smell_value']<=2:
    r['odor_status']='explicit_absence';ox.put(r,['no_odor'])
   else:
    if re.search(r'\b(?:no|not|without|never|isn.t|don.t|can.t|didn.t)\b',desc):flag(r,'negation_in_description')
    ox.put(r,ox.find_terms(desc))
   yield r
def sub_map():
 pairs={'new_book':['New book'],'no_odor':['No Odour'],'wood_fire':['Chimney (burnt wood)'],'sewage_drain':['Waste water','Sewage'],'sludge_leachate':['Sludge','Leachate'],'decay':['Decomposed waste'],'refuse':['Fresh waste','Waste bin','Waste truck'],'sulfur_rotten_egg':['Sulphur','Rotten eggs'],'oil_petroleum':['Oil / Petrochemical','Fuel'],'gas':['Gas','Biogas'],'manure_farm':['Organic fertilizers (manure/slurry)','Animal food','Animal feed'],'chemical':['Chemical','Amines','Ammines','Ketone / Ester / Acetate / Ether','Plastic'],'traffic_exhaust':['Traffic'],'beer_fermentation':['Malt / Hop','Alcohol'],'asphalt_rubber':['Asphalt / Rubber'],'flower':['Flowers'],'vegetation':['Forest / Trees / Nature','Fresh grass','Mint / Rosemary / Lavander','Wood'],'food_preparation':['Food','Cooked meat','Cabbage soup'],'food_other':['Aroma / Flavour','Fruit','Raw meat','Milk / Dairy','Cocoa'],'coffee':['Coffee'],'fried_food':['Fat / Oil'],'carrion':['Dead animal'],'bakery':['Bread / Cookies','Bakeries'],'fish_seafood':['Fish'],'earth_rain':['Humidity / Wet soil'],'ammonia':['Ammonia'],'chlorine_bleach':['Chlorine'],'fresh_paint':['Paint','Glue / Adhesive'],'body_sweat':['Sweat'],'urine':['Urine'],'ocean':['Sea'],'scent_product':['Perfume'],'factory':['Metal','Leather'],'biofilter':['Biofilter'],'unspecified':["I don't know",'NA'],'other':['Other']}
 return {s:('other_chemical' if key=='chemical' else key) for key,values in pairs.items() for s in values}
def dnoses():
 rows=list(csv.DictReader(open('raw/dnoses/1.csv',encoding='utf8')))
 for v in rows:
  v['latitude']=float(v['Latitude']);v['longitude']=float(v['Longitude'])
 locate(rows);mapping=sub_map()
 lev=['Not perceptible','Very weak','Weak','Distinct','Strong','Very strong','Extremely strong']
 for v in rows:
  if v['Zone']=='Test_Notificaciones':continue
  h=v['Annoy'];status='explicit_absence' if v['Type']=='No Odor' else 'reported'
  r=dict(source_id='dnoses',record_id=rid('oc',v['ID Odour']),observation_type='citizen_report',country=v['country'],city=v['city'],area=v['Zone'],location_basis='app_point_'+v['geo_rule'],intensity=lev.index(v['Intentity']),intensity_label=v['Intentity'],intensity_scale='dnoses_ordinal_0_6',pleasantness='negative' if 'unpleasant' in h.lower() else 'positive' if 'pleasant' in h.lower() else 'neutral',hedonic_label=h,duration=v['Duration'],native_category=v['Type'],native_detail=v['Subtype'],verification=v['Verified'],odor_status=status,extraction_rule='native_menu')
  stamp(r,v['day']+'T'+v['time'],None,'second','app_date_unspecified_zone')
  coords(r,v['latitude'],v['longitude'],3)
  if (r['intensity']==0)!=(status=='explicit_absence'):flag(r,'scale_presence_disagree')
  if v['Verified']=='No':flag(r,'source_unverified')
  if not v.get('country'):flag(r,'unresolved_country')
  yield ox.put(r,[mapping[v['Subtype']]])
if __name__=='__main__':
 for name in sys.argv[1:] or ['dnoses','cmu']:
  export(globals()[name](),name)

