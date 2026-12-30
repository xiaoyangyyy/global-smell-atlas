"""Published World Bank Microdata Library metadata only. No restricted files, no re-creation of individual records."""
from common_world import *
from wb_pages import page,etree,html
from wb_catalog import BASE
GHS=[(2002,919,1013),(2003,920,865),(2005,922,970),(2006,923,1147),(2007,924,821),(2008,925,1125),
 (2009,926,395),(2010,927,41),(2013,2068,49),(2015,2773,44),(2016,2879,531),(2018,3512,44),(2024,6792,632)]
ITEMS=[
 ('IQ',69,5619,'area_odor_impact','survey','2006-11','2007-12','居住环境中难闻气味的影响程度'),
 ('IQ',2334,365,'area_odor_impact','survey','2012-01','2013-02','居住环境中异味的影响程度'),
 ('PS',8300,145,'area_odor_frequency','survey','2023-01','2023-12','住宅附近气味问题严重的频率'),
 ('PS',8300,146,'area_odor_peak','follow_up','2023-01','2023-12','进一步询问异味影响时段'),
 ('PS',8300,147,'area_odor_origin','follow_up','2023-01','2023-12','进一步询问主要异味来源'),
 ('TZ',2232,2656,'fecal_odor_near_home','endline','2012-05','2012-11','住宅内外能否闻到人或动物粪便味'),
 ('TZ',2232,2778,'latrine_odor_intensity','endline','2012-05','2012-11','厕所内粪尿气味强度'),
 ('ET',6114,2349,'latrine_odor_code','baseline','2017-03','2017-04','调查员记录的厕所粪尿气味代码，未标注方向'),
 ('ET',6114,3152,'latrine_odor_code','midline','2018-03','2018-04','调查员记录的厕所粪尿气味代码，未标注方向'),
 ('ET',6114,2609,'latrine_odor_code','endline','2019-03','2019-04','调查员记录的厕所粪尿气味代码，未标注方向'),
 ('PE',1555,1136,'fecal_odor_near_home','baseline','2008-04','2008-08','住宅内外能否闻到粪便味'),
 ('PE',1555,2514,'fecal_odor_near_home','endline','2011-02','2011-06','能否闻到人或动物粪便味'),
 ('IN',2033,1962,'fecal_odor_near_home','baseline','2009-06','2009-07','住宅内外能否闻到粪便味'),
 ('IN',2033,2682,'fecal_odor_near_home','endline','2011-02','2011-03','住宅内外能否闻到粪便味'),
 ('VN',1242,7460,'fecal_odor_near_home','endline','2011','2011','能否闻到人或动物粪便味'),
 ('YE',6001,73,'drinking_water_smell_rating','round_2','2023-01','2023-03','饮用水气味评价，1 至 5 分')]+[
 ('ZA',k,v,'drinking_water_free_of_smell','annual',str(y),str(y),'饮用水是否无异味，肯定回答为无异味')for y,k,v in GHS]
def make():
 results=[];credits=[];annual=[]
 for cc,k,vid,item,wave,start,end,interpretation in ITEMS:
  p=get('wb/meta/'+str(k)+'.xml',BASE+'metadata/export/'+str(k)+'/ddi',timeout=45,tries=2,delay=1.5)
  t=etree.parse(str(p))
  sid=[n.text.strip()for n in t.findall('.//{*}IDNo') if n.text and '_' in n.text and not n.text.strip().startswith('DDI_')][-1]
  credit=' / '.join(dict.fromkeys(' '.join(i.text.split())for i in t.findall('.//{*}AuthEnty') if i.text))
  name=next(' '.join(e.text.split()) for e in t.findall('.//{*}titl')if e.text and len(e.text.strip())>4)
  v=t.find('.//{*}var[@ID="V'+str(vid)+'"]')
  var=v.get('name');fid=v.get('files');n=f'{k}_{vid}'
  h=page(k,vid);href=js(str(h)+'.source.json')['requested']
  file_desc=t.find('.//{*}fileDscr[@ID="'+fid+'"]')
  entry_name=(file_desc.findtext('.//{*}fileName')or'').strip()
  nfile=(file_desc.findtext('.//{*}caseQnty')or'').strip()
  tree=html.fromstring(h.read_bytes())
  tab=tree.xpath('//table[.//tr/td]')
  assert len(tab)==1,n
  cells=[[' '.join(m.text_content().split())for m in r.xpath('td')] for r in tab[0].xpath('.//tr[td]')]
  rows=[]
  for raw in cells:
   if not raw or not raw[0]:continue
   code,label,num=raw[:3]
   if not num and not label and code.lower()=='sysmiss':continue
   assert num.replace(',','').isdigit(),(n,raw)
   count=int(num.replace(',',''))
   goods={'area_odor_impact':'1234','area_odor_frequency':'1234','area_odor_peak':'1234','area_odor_origin':'1234567','fecal_odor_near_home':'12',
    'latrine_odor_intensity':'123','latrine_odor_code':'01','drinking_water_free_of_smell':'12','drinking_water_smell_rating':'12345'}[item]
   usable=code in set(goods)
   rows.append((code,label,count,usable))
  nall=sum(z[2]for z in rows);valid=sum(z[2] for z in rows if z[3])
  assert valid>0 and (not nfile or int(nfile)==nall),(n,nall,nfile)
  flag='unweighted_file_counts'
  if k==6792:flag+='|limited_1000_rows'
  if k==1555 and wave=='baseline':flag+='|use_ddi_fieldwork_dates'
  if k==6114:flag+='|unlabelled_codes'
  if wave=='follow_up':flag+='|conditional_item'
  for code,label,count,usable in rows:
   results.append(dict(item_key=n,country=cc,fieldwork_from=start,fieldwork_to=end,wave=wave,indicator=item,interpretation_zh=interpretation,
    source_variable=var,response_code=code,response_label=label,frequency=count,in_denominator=usable,usable_n=valid,file_rows=nall,
    pct_of_usable=round(count*100/valid,5)if usable else None,flags=flag))
  credits.append(dict(item_key=n,country=cc,study_id=sid,catalog=k,title=name,credit=credit,
      source_file=entry_name,source_variable=var,file_id=fid,variable_id='V'+str(vid),variable_url=href,study_url=f'https://microdata.worldbank.org/catalog/{k}',
      metadata_url=js(str(p)+'.source.json')['requested'],terms_url='https://microdata.worldbank.org/terms-of-use'))
  if cc=='ZA':
   count={r[0]:r[2]for r in rows}
   annual.append(dict(country=cc,year=int(start),item_key=n,free_of_smell_yes=count['1'],free_of_smell_no=count['2'],
    valid_yes_no=valid,remaining_in_file=nall-valid,odor_pct_of_yes_no=round(100*count['2']/valid,4),
    within_long_series=(k!=6792),status='limited_1000_rows' if k==6792 else 'reported'))
 ctocsv(S/'survey_frequencies.csv',results)
 ctocsv(M/'survey_sources.csv',credits)
 for y in range(2002,2026):
  if y not in [i['year']for i in annual]:annual.append(dict(country='ZA',year=y,status='no_published_counts_found' if y in (2011,2025) else 'not_in_current_extract',within_long_series=False))
 ctocsv(S/'south_africa_water_smell.csv',sorted(annual,key=lambda i:i['year']))
 print('surveys',len(results),len(credits),len(set(r['country']for r in results)),sum(r['valid_yes_no']for r in annual if r['within_long_series']))
if __name__=='__main__':make()
