from get_kr import *
names_zh='首尔 釜山 大邱 仁川 光州 大田 蔚山 世宗 京畿 江原 忠北 忠南 全北 全南 庆北 庆南 济州'.split()
names_en='Seoul Busan Daegu Incheon Gwangju Daejeon Ulsan Sejong Gyeonggi Gangwon Chungbuk Chungnam Jeonbuk Jeonnam Gyeongbuk Gyeongnam Jeju'.split()
def build():
 p=RAW/'kr/mcee_20260708.hwpx'
 tables=list(parse(p))
 assert len(tables)==1
 data=tables[0]
 assert [r[0] for r in data[2:]]=='전국 서울 부산 대구 인천 광주 대전 울산 세종 경기 강원 충북 충남 전북 전남 경북 경남 제주'.split()
 periods=[int(s.rstrip('년'))for s in data[1]]
 assert periods==list(range(2021,2026))
 ot=[];regions=[]
 for i,y in enumerate(periods,1):
  def amount(r):return int(r[i].replace(',','').strip())
  val=amount(data[2])
  c=dict(source_id='kr_mcee',country='KR',year=y,frequency='year',unit='complaints',released='2026-07-08',source_url=REF)
  rows=[dict(**c,scope='province_or_city',region_ko=v[0],region_en=names_en[j],region_zh=names_zh[j],odor_complaints=amount(v)) for j,v in enumerate(data[3:])]
  check=sum(x['odor_complaints']for x in rows)
  assert check==val
  ot.append(dict(**c,scope='total',odor_complaints=val,sum_regions=check));regions.extend(rows)
 ctocsv(OUT/'statistics/korea_regions_year.csv',regions)
 ctocsv(OUT/'statistics/korea_total_year.csv',ot)
 log('build',f'Korea matched national totals for {len(ot)} years, {len(regions)} province / major-city rows')
if __name__=='__main__':build()
