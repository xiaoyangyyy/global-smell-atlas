"""Merge one or more field_log exports locally. Python 3.11+, standard library only."""
from pathlib import Path
import argparse,csv,datetime as dt,re,math
ROOT=Path(__file__).resolve().parent
with (ROOT/'blank_template.csv').open(encoding='utf-8-sig',newline='')as f:fields=next(csv.reader(f))
with (ROOT.parent/'metadata/odor_taxonomy.csv').open(encoding='utf-8-sig',newline='')as f:tax={r['odor_subcategory']:r['odor_category']for r in csv.DictReader(f)}
def verify(r):
 def check(test,field):
  if not test:raise ValueError('请核对 '+field)
 check(set(r)==set(fields)and all(isinstance(x,str)for x in r.values()),'列数')
 check(all(not re.match(r'^\s*[=+@-]',s)and not re.search('[\x00-\x1f]',s)for k,s in r.items()if k not in ('latitude','longitude')),'单元格字符')
 check(re.fullmatch('field_[0-9a-f]{24}',r['record_id']),'record_id')
 check(r['source_id']=='field_local' and r['date_basis']=='field_observed' and r['observation_type']=='field_observation'and r['extraction_rule']=='field_entry','数据类型')
 check(re.fullmatch('[A-Z]{2}',r['country'])and r['city']and not re.search(r'[<>@]|\d{4}',r['city']),'country 或 city')
 check(r['place_type'] in 'street park waterfront residential industrial school market retail restaurant cafe transit lodging office farm other'.split(),'place_type')
 check(r['perception_location'] in ('indoor','outdoor','mixed') and r['source_location'] in ('indoor','outdoor',''),'环境')
 check(r['pleasantness']in ('negative','positive','neutral',''),'pleasantness')
 check(r['duration'] in ('','lt_1_min','1_to_10_min','gt_10_to_60_min','gt_60_min'),'duration')
 check(r['record_precision']==r['time_precision']=='minute','时间精度')
 check(re.fullmatch(r'UTC[+-](0\d|1[0-4]):[0-5]\d',r['timezone']),'timezone')
 t=dt.datetime.fromisoformat(r['record_date']+'T'+r['record_time']+r['timezone'][3:])
 check(abs(t.utcoffset())<=dt.timedelta(hours=14)and t==dt.datetime.fromisoformat(r['recorded_at_utc'])and r['recorded_at_utc'].endswith('Z'),'recorded_at_utc')
 check(t.second==0 and t.microsecond==0 and t<=dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=5),'观察时刻')
 check(all(int(r[k])==getattr(t,k)for k in ['year','month','day','hour']),'年月日时')
 part='night' if t.hour<5 else 'morning' if t.hour<12 else 'afternoon' if t.hour<18 else 'evening' if t.hour<21 else 'night'
 check(r['time_of_day']==part,'time_of_day')
 sub=r['odor_subcategory'];score=int(r['intensity'])
 check(tax.get(sub)==r['odor_category']and (sub=='no_odor')==(score==0),'气味分类')
 check(r['intensity_scale']=='field_0_6' and 0<=score<=6 and r['intensity_label']==['未闻到','极弱','弱','清晰','强','很强','极强'][score],'强度')
 check(r['odor_status']==('reported' if score else 'explicit_absence'),'odor_status')
 check(score or not (r['pleasantness'] or r['source_location']),'零强度记录')
 check(not any(r[k] for k in 'area review_date native_category native_detail verification additional_odors evidence_language hedonic_label extraction_confidence'.split()),'未使用字段')
 if r['latitude']or r['longitude']:
  for k,lim in [('latitude',90),('longitude',180)]:
   check(re.fullmatch(r'-?\d{1,3}\.\d{3}',r[k])and abs(float(r[k]))<=lim,k)
  check(r['grid_degrees']=='0.001' and r['location_basis']=='field_grid'and not r['quality_flags'],'坐标精度')
 else:check(not r['grid_degrees']and r['location_basis']=='field_city' and r['quality_flags']=='no_coordinates','无坐标记录')
def combine(paths,out):
 data={};total=0
 for p in paths:
  with p.open(encoding='utf-8-sig',newline='')as f:
   rd=csv.DictReader(f)
   if rd.fieldnames!=fields:raise ValueError(f'{p.name} 的表头与现场版不符')
   for i,r in enumerate(rd,2):
    try:
     verify(r);total+=1
     if r!=data.setdefault(r['record_id'],r):raise ValueError('同一编号内容不同')
    except (ValueError,TypeError,OverflowError)as e:raise ValueError(f'{p.name} 第 {i} 行，{e}')from e
 if not data:raise ValueError('没有填过的观察记录')
 with out.open('x',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data.values())
 print(f'读取 {total} 行，按编号保留 {len(data)} 行，输出到 {out}')
if __name__=='__main__':
 p=argparse.ArgumentParser(description='校验并合并现场采集 CSV，不覆盖原文件')
 p.add_argument('inputs',type=Path,nargs='+');p.add_argument('--out',type=Path,required=True)
 args=p.parse_args()
 try:combine(args.inputs,args.out)
 except (ValueError,OSError,csv.Error)as e:p.error(str(e))

