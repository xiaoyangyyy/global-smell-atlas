"""A fixed, global settlement grid. No point or day invented for country-only reviews."""
from core import *
from lxml import html
import numpy as np
from functools import lru_cache
REGION_ZH={'Africa':'非洲','Asia':'亚洲','Europe':'欧洲','Latin America and the Caribbean':'拉丁美洲和加勒比地区','Northern America':'北美地区','Oceania':'大洋洲','Antarctica':'南极洲'}
REGIONS=tuple(list(REGION_ZH)[:-1])
SMOD={10:('water','水面'),11:('very_low_density_rural','极低密度农村'),12:('low_density_rural','低密度农村'),
13:('rural_cluster','农村聚落'),21:('suburban_or_periurban','近郊或城郊'),22:('semi_dense_urban_cluster','中等密度城镇聚落'),23:('dense_urban_cluster','高密度城镇聚落'),30:('urban_centre','城市中心区')}
@lru_cache(maxsize=1)
def area_map():
 root=html.fromstring((RAW/'geo/m49.html').read_text(encoding='utf8'))
 tables=[]
 for lang in ['EN','ZH']:
  t={}
  for row in root.xpath(f'//table[@id="downloadTable{lang}"]//tr')[1:]:
   z=[' '.join(a.text_content().split())for a in row.xpath('.//td')]
   if len(z)>=12:t[z[10]]=z
  tables.append(t)
 eng,zh=tables
 assert set(eng)==set(zh) and len(eng)==248
 out={}
 for code,z in eng.items():
  region=z[5]if z[3]=='Americas'else z[3]or'Antarctica'
  assert code and region in REGION_ZH,(code,region,z)
  sub=z[7]or z[5]or region
  out[code]=dict(country=code,country_en=z[8],country_zh=zh[code][8],comparison_region=region,region_zh=REGION_ZH[region],
    subregion=sub,subregion_zh=zh[code][7]or zh[code][5]or REGION_ZH[region],
    area_code_basis='UN_M49',m49=z[9],iso3=z[11])
 # Statistical extensions for labels present in the input files. These are not additional M49 rows.
 for cc,alpha3,en,cn,ref in [('TW','TWN','Taiwan','台湾','JP'),('XK','','Kosovo','科索沃','AL')]:
  out[cc]=dict(out[ref],country=cc,country_en=en,country_zh=cn,area_code_basis='source_extension',m49='',iso3=alpha3)
 assert len(out)==250
 return out
def urban_class(lat,lon):
 import pyproj,rasterio
 from rasterio.windows import Window
 lat=np.asarray(lat,dtype='float64');lon=np.asarray(lon,dtype='float64')
 assert lat.shape==lon.shape
 result=np.zeros(len(lat),dtype=np.int8)
 if len(lat)==0:return result
 with rasterio.Env(GDAL_CACHEMAX=56000000,GDAL_NUM_THREADS='1',GDAL_PAM_ENABLED='NO'):
  with rasterio.open(RAW/'geo/smod_2020.tif')as src:
   project=pyproj.Transformer.from_crs(4326,src.crs,always_xy=True)
   x,y=project.transform(lon,lat)
   t=src.transform
   assert t.a==1000 and t.e==-1000 and t.b==0 and t.d==0
   with np.errstate(invalid='ignore'):
    yy=np.floor((y-t.f)/t.e).astype('int32');xx=np.floor((x-t.c)/t.a).astype('int32')
   valid=(xx>=0)&(xx<src.width)&(yy>=0)&(yy<src.height)
   for start in sorted(set(yy[valid]//512)):
    i=np.where(valid&(yy//512==start))[0]
    y0=int(start*512)
    x0=int(xx[i].min());x1=int(xx[i].max())+1
    view=src.read(1,window=Window(x0,y0,x1-x0,min(512,src.height-y0)))
    vals=view[yy[i]-y0,xx[i]-x0]
    assert set(np.unique(vals)).issubset(set(SMOD)|{src.nodata,0}),np.unique(vals)
    result[i]=np.where(vals>0,vals,0).astype('int8')
 return result
def dictionary():
 codes=area_map()
 ctocsv(OUT/'metadata/regions.csv',[codes[k]for k in sorted(codes)])
 ctocsv(OUT/'metadata/ghsl_classes.csv',[dict(ghsl_2020=k,settlement_type=v[0],name_zh=v[1],urban_or_periurban=k>=21)for k,v in SMOD.items()])
if __name__=='__main__':
 dictionary()
 print('Region mapping',collections.Counter(q['comparison_region']for q in area_map().values()))
 validate=urban_class([51.5072,39.904,6.5244,-1.286,19.4326,-33.87,0,float('nan')],[-.1276,116.407,3.379,36.817,-99.133,151.2,0,float('nan')])
 print('sample class',validate)
 assert list(validate[:5])==[30]*5 and not validate[-1]

