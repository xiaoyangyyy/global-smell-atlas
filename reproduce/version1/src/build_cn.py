"""Structured facts keyed to official inspection tables. No complaint or address strings."""
from core import *
from ontology import put
URLS={
 "yn03": "https://www.yn.gov.cn/ztgg/hbdc/bdbg/blqk/202405/P020240522692615731461.pdf",
 "sh33": "https://www.shanghai.gov.cn/cmsres/37/3754d2f5b16246d4aa96a1b837026d61/ca3d7759d5047c612637fe6b3ebca9cd.pdf",
 "sh22": "https://www.shanghai.gov.cn/cmsres/c1/c13ff117844b4485aacbad59f0f93161/0d97a0ee963957a9b3be9ce3356f88c7.pdf",
 "sh27": "https://www.shanghai.gov.cn/cmsres/f9/f9a8897166f64c1aa78f95efca29c88d/988d6c6f763c9d85215f6484c49c7b20.pdf",
 "sh23": "https://www.shanghai.gov.cn/cmsres/df/df18e449a05f453a808cdd5084cf8d49/236105b88b973e27de461aa84634847c.pdf",
 "zj03qz": "https://zjjcmspublic.oss-cn-hangzhou-zwynet-d01-a.internet.cloud.zj.gov.cn/jcms_files/jcms1/web3084/site/attach/0/4db03bec4adf48ce8af9732b0e66fc33.pdf",
 "cq19p1": "https://www.cq.gov.cn/zt/hbdc/bdbg/202406/P020240606556211189454.pdf",
 "cq15p1": "https://www.cqqj.gov.cn/ztzl/hbdc/202406/P020240601355041932153.pdf"
}
def cases():
 audit=[]
 with open('src/cn_facts.csv',encoding='utf-8-sig') as f:
  for v in csv.DictReader(f):
   code=v['case_code'];grp=v['batch_key'];area=v['area']
   assert re.fullmatch('[DX]3[A-Z]{2}20[0-9]{10}',code)
   when=dt.datetime.strptime(code[4:12],'%Y%m%d')
   city='上海市' if grp.startswith('sh') else '重庆市' if grp.startswith('cq') else area if area.endswith('市') else None
   rec=rid('cn',code)
   r=dict(record_id=rec,source_id='cn_inspection',observation_type='government_case',country='CN',city=city,area=area,location_basis='case_administrative_area',odor_status='odor_text_case',verification=v['case_verification'],extraction_rule='complaint_column_curated',evidence_language='zh',quality_flags='selected_batches|case_wide_finding|no_coordinates')
   stamp(r,when,None,'day','case_code_date')
   audit.append(dict(record_id=rec,batch=grp,source_row=v['source_row'],url=URLS[grp]))
   yield put(r,[v['odor_term']])
 ctocsv(OUT/'metadata/cn_case_references.csv',audit)
if __name__=='__main__':
 assert export(cases(),'cn_inspection')==87
