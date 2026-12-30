"""Render the coverage figures using Python, GeoPandas, Pyogrio and Matplotlib.

Pass a local Natural Earth 5.1.1 map-units zip to --basemap.
https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_0_map_units.zip
Outputs contain no street locations. Counts are by area, not population or concentration.
"""
from __future__ import annotations
import argparse, csv, hashlib, sys
from pathlib import Path
from collections import Counter
import numpy as np
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import Rectangle,Polygon
from matplotlib import rcParams
from pyproj import Transformer
from shapely import get_parts

ROOT=Path(__file__).resolve().parents[1]
DIGEST='45bebe2aaf8bf42b9daf4428594925bcb11eabd32fe9dc6e0acf681438053eb5'
PROJ='ESRI:54030'
PALETTE=['#eeb666','#c6e6db','#8dcec4','#47aaa8','#1c7587','#154460']
def bucket(r):
    if r['account_only'].lower()=='true':
        assert int(r['main_n'])==1
        return 0
    n=int(r['main_n'])
    return 1+(n>=10)+(n>=100)+(n>=1000)+(n>=10000)
def make_units(p):
    assert hashlib.sha256(p.read_bytes()).hexdigest()==DIGEST, 'Use the specified Natural Earth version.'
    with (ROOT/'statistics/area_evidence.csv').open(encoding='utf-8-sig',newline='')as f:
        records={r['country']:r for r in csv.DictReader(f)}
    assert len(records)==250
    countries={k:bucket(r)for k,r in records.items()}
    counts=Counter(countries.values())
    frame=gpd.read_file(p.resolve(),engine='pyogrio',columns=['ISO_A2_EH','ADM0_A3','GU_A3','GEOUNIT'])
    def match(r):
        if r.ADM0_A3=='UMI':return 'UM'
        if r.ISO_A2_EH in records:return r.ISO_A2_EH
        return None
    frame['country']=frame.apply(match,axis=1)
    assert set(records)==set(frame.country.dropna())
    print('Area classes:',[counts[i]for i in range(6)],flush=True)
    frame=frame.to_crs(PROJ)
    # Separate map units pointing to the same code share a fill.
    frame['fill']=[PALETTE[countries[k]] if k else '#dadedd' for k in frame.country]
    frame.geometry=frame.geometry.simplify(5100,preserve_topology=True)
    # Use the largest component of tiny map units for visibility, never as an event location.
    dots=[]
    for k,unit in frame.dropna(subset=['country']).groupby('country'):
        if unit.geometry.area.sum()<42000*1000000:
            poly=max((p for g in unit.geometry for p in get_parts(g)if p.geom_type=='Polygon'),key=lambda p:p.area)
            t=poly.representative_point()
            dots.append((t.x,t.y,unit.iloc[0]['fill']))
    print('Small area symbols:',len(dots),flush=True)
    return frame,dots,counts
def draw(frame,dots,counts,lang,folder):
    zh=lang=='zh'
    rcParams['font.family']='sans-serif'
    rcParams['font.sans-serif']=(['Microsoft YaHei','Noto Sans CJK SC','Source Han Sans SC','DejaVu Sans'] if zh else ['Segoe UI','DejaVu Sans'])
    rcParams['axes.unicode_minus']=False
    rcParams['figure.dpi']=110
    fig=plt.figure(figsize=(16.5,9.3),facecolor='#f9faf9')
    ax=fig.add_axes([.019,.157,.962,.737])
    ax.set_aspect('equal')
    ax.set_axis_off()
    trans=Transformer.from_crs('EPSG:4326',PROJ,always_xy=True)
    yy=np.linspace(-90,90,361)
    x,y=trans.transform(np.full_like(yy,180),yy)
    outline=np.column_stack((np.r_[x,-x[::-1]],np.r_[y,y[::-1]]))
    ax.add_patch(Polygon(outline,closed=True,color='#e6eef0',linewidth=0,zorder=0))
    for lng in range(-150,180,30):
        mx,my=trans.transform(np.full_like(yy,lng),yy)
        ax.plot(mx,my,lw=0.55,color='#d1dfe2',zorder=1)
    for lat in range(-60,61,30):
        xx,zz=trans.transform([-180,180],[lat,lat])
        ax.plot(xx,zz,lw=0.55,color='#d1dfe2',zorder=1)
    frame.plot(ax=ax,color=frame['fill'],edgecolor='white',linewidth=.48,zorder=2,aspect='equal')
    if dots:
        u,v,c=zip(*dots)
        ax.scatter(u,v,s=17,c=c,edgecolors='#ffffff',linewidths=.62,zorder=3)
    ax.set_xlim(-17.21e6,17.21e6)
    ax.set_ylim(-8.72e6,8.72e6)
    ink='#173449';muted='#466876'
    fig.text(.041,.932,'各国家和地区的记录数' if zh else 'Records by country or area',fontweight='bold',ha='left',va='center',fontsize=29,color=ink)
    fig.text(.958,.931,'全球城市气味时空图谱   /   2026.12.30' if zh else 'GLOBAL SMELL ATLAS    /    30 DEC 2026',ha='right',va='center',fontsize=15.5,color=muted)
    levels=(['仅有公开记述','其余 1–9 条','10–99 条','100–999 条','1,000–9,999 条','≥ 10,000 条']if zh else['Account only','Other 1–9','10–99','100–999','1,000–9,999','10,000+'])
    for i,(lab,col)in enumerate(zip(levels,PALETTE)):
        x0=.040+.155*i
        fig.add_artist(Rectangle((x0,.134),.143,.015,transform=fig.transFigure,color=col,linewidth=0))
        fig.text(x0,.105,lab,va='center',ha='left',fontsize=15.3,color=ink,fontweight='bold')
        fig.text(x0,.073,(str(counts[i])+' 个地区')if zh else f'{counts[i]} areas',va='center',ha='left',fontsize=13.9,color=muted)
    msg='按地区统计，另有 51 条归属不明。圆点标识小面积地区。' if zh else '51 unassigned records omitted. Dots identify small areas.'
    fig.text(.040,.022,msg,ha='left',va='center',fontsize=12.7,color=muted)
    fig.text(.958,.022,'Natural Earth  ·  Robinson',ha='right',va='center',fontsize=12.7,color=muted)
    folder.mkdir(exist_ok=True,parents=True)
    fig.savefig(folder/f'coverage-{lang}.png',dpi=130,facecolor=fig.get_facecolor(),metadata={'Title':'Global Smell Atlas, 2026-12-30','Source':'Natural Earth map units 5.1.1 and Global Smell Atlas'})
    plt.close(fig)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--basemap',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=ROOT/'docs')
    opt=parser.parse_args()
    values=make_units(opt.basemap)
    for locale in ['zh','en']:
        draw(*values,locale,opt.out)
    print('OK',flush=True)
