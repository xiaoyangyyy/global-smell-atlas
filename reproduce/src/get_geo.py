from net import *
import csv
from lxml import html
def m49():
 f=get('geo/m49.html','https://unstats.un.org/unsd/methodology/m49/overview/',timeout=120)
 root=html.fromstring(f.read_text(encoding='utf8'))
 tables=[]
 for lang in ['EN','ZH']:
  t={}
  for row in root.xpath(f'//table[@id="downloadTable{lang}"]//tr')[1:]:
   z=[' '.join(a.text_content().split())for a in row.xpath('.//td')]
   if len(z)>=12:t[z[10]]=z
  tables.append(t)
 eng,zh=tables
 assert set(eng)==set(zh) and len(eng)>240
 print('m49',len(eng),[x for x in ['TW','CN','HK','XK','AQ']if x in eng])
def ghsl():
 u='https://jrc-ghsl.s3.eu-central-1.amazonaws.com/ghs-smod/r2023a/54009/1000m/2020/GHS_SMOD_E2020_GLOBE_R2023A_54009_1000_V2_0.tif'
 p=get('geo/smod_2020.tif',u,timeout=210)
 import rasterio
 with rasterio.open(p)as f:print(p,p.stat().st_size,f.shape,f.dtypes,f.crs,f.nodata)
if __name__=='__main__':
 m49();ghsl()
