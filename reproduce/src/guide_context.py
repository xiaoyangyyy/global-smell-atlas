"""Manually reviewed, purposive travel-guide context. No experiences imputed from revision times."""
from common_world import *
# (candidate id in the checked dump, country/territory, setting type, standardized label, contextual object)
NOTES="""3 GH lodging unknown_foul room
4 ET river unspecified river
6 ZA farmland flower citrus_blossom
162 BF lodging mould_musty room
212 EG retail scent_product perfume_shop
213 EG neighborhood refuse garbage_processing
355 TZ coast sewage_drain sewer_outlet
413 GH historical_site other bodily_fluids
520 ET lodging tobacco room
649 TZ lodging unspecified hotel_annex
719 UG lake sewage_drain sewage_inflow
822 ET lodging sewage_drain bathroom
934 SN market unknown_foul fish_market
938 MA lodging unknown_foul hotel
962 KM island flower ylang_ylang
994 KE river other_chemical river
1154 ZA bakery bakery bread
1345 EG spring unknown_foul hot_spring
1398 NA coastal_colony animal fur_seals
1413 EG casino tobacco interior
1488 MA lodging toilet_bathroom bathroom
1530 TN market scent_product|spices|fried_food|refuse market
2237 NG lodging tobacco hall
2355 MA lodging no_odor mould_not_detected_on_dated_visit
231 AU campsite ocean washing_area
720 AU campground toilet_bathroom pit_toilet
763 KI lagoon unknown_foul lagoon
942 AU bar mould_musty lounge
1108 AU coast decay dead_shellfish
1122 AU restaurant food_preparation pizza
1223 NZ town sulfur_rotten_egg geothermal
1277 AU grove vegetation wood
1593 NZ retail scent_product incense
55 CL lodging scent_product incense
240 CR volcano sulfur_rotten_egg crater
282 PE town fish_seafood cannery
322 BO lodging toilet_bathroom bathroom
830 BO street unknown_foul street
949 MX market refuse|vegetation garbage_and_herbs
1004 BS port sewage_drain sewer_pipe
1257 GT lodging mould_musty room
1270 BR river unspecified Pinheiros_River
1358 GS island unknown_foul Visokoi_Island
1455 MX town factory refinery_exhaust
1531 CO dock sludge_leachate waterfront
66 TM thermal_cave sulfur_rotten_egg Kow_Ata
96 TH transport traffic_exhaust tuk_tuk
160 IL bakery bakery bread
164 TR spring sulfur_rotten_egg warm_water
199 TR lodging tobacco interior
432 TR lodging tobacco room
543 CN farmland manure_farm cattle_dung_and_fertilizer
663 JP bath sulfur_rotten_egg riverside_bath
733 MM town vegetation fir
780 IN street food_other sweets
9 IT harbor sulfur_rotten_egg harbor
71 ES lodging tobacco room
387 DE cafe coffee coffee
615 IS tap sulfur_rotten_egg hot_water
1064 MK village sulfur_rotten_egg village
1220 ES gorge sewage_drain river
1454 FI festival smoke_burning fireworks
94 CA restaurant unspecified barbecue_restaurant
266 CA ice_cream_shop bakery waffle_cones
482 CA lodging mould_musty lodging
1115 CA natural_site flower wildflowers
1510 CA building mould_musty interior
1542 CA cabin vegetation cedar"""
def run():
 a=js('tmp/voy_en.json');m=area_map()
 h=js('raw/voy/enwikivoyage-latest-pages-articles.xml.bz2.source.json')
 assert h['bytes']==133409953 and len(a)==2499
 types={r['odor_subcategory']:r['odor_category']for r in loadrows(M/'odor_taxonomy.csv')}
 out=[]
 for s in NOTES.splitlines():
  idx,cc,where,tags,obj=s.split()
  entry=a[int(idx)];rev=entry['revision'];subject=entry['title']
  assert entry['number']==int(idx)
  t=tags.split('|')
  assert set(t)<=set(types)
  out.append(dict(reference_id=rid('voy',rev,idx),country=cc,comparison_region=m[cc]['comparison_region'],guide_article=subject,
    context_object=obj,place_type=where,odor_category=types[t[0]],odor_subcategory=t[0],additional_odors='|'.join(t[1:])or None,
    evidence_type='guide_description',status='explicit_absence' if t[0]=='no_odor'else 'described',
    mentioned_date='2026-05-31' if int(idx)==2355 else None,revision_utc=entry['revision_utc'],page_id=entry['page_id'],revision=rev,
    source_url='https://en.wikivoyage.org/w/index.php?oldid='+str(rev),credit='Wikivoyage contributors, '+subject,
    license='CC BY-SA 4.0',license_url='https://creativecommons.org/licenses/by-sa/4.0/'))
 assert len(set(i['reference_id']for i in out))==len(out)
 ctocsv(OUT/'context/guide_descriptions.csv',out)
 print('Guide references',len(out),len(set(i['country']for i in out)),collections.Counter(i['comparison_region']for i in out))
 print('Verify labels',[(i['country'],i['guide_article'])for i in out if i['country']in ('CN','IS','GS','TM','KI','MA','JP','MM','NG')])
if __name__=='__main__':run()
