"""Read percentages as printed and explicitly separate approximate chart readings from counts."""
from common_world import *
from get_sa import pdfs
import numpy as np
import pymupdf as fitz,re,statistics
d=fitz.open("raw/south_africa/uha.pdf")
p=d[47]; lines=p.get_drawings()
def atx(path,x):
 y=[]
 for kind,a,*_,b in path:
  if min(a.x,b.x)<x<max(a.x,b.x):
   y.append(a.y+(b.y-a.y)*(x-a.x)/(b.x-a.x))
 assert len(y)==2,(x,y)
 return statistics.mean(y)
def top(path,x):
 return min(a.y+(b.y-a.y)*(x-a.x)/(b.x-a.x)for k,a,b in path if min(a.x,b.x)<x<max(a.x,b.x))
def pct(y):return (284.40-y)*18/(284.40-91.20)
label_x=[(x[0]+x[2])/2 for x in p.get_text('words') if re.fullmatch('[0-2][0-9]:00',x[4])]
hourly=[pct(atx(lines[4]['items'],x+.006)) for x in label_x]
week=[pct(top(lines[2]['items'],label_x[i]+.006))for i in range(2,21,3)]
def uha():
 assert len(hourly)==24 and len(week)==7
 text=[d[i].get_text() for i in (45,46,47)]
 assert '92,497' in text[0] and '01 January' in text[0] and '31 May 2017' in text[0]
 def perc(t):return re.findall(r'^(<?[0-9]+(?:[.][0-9]+)?)%$',t,re.M)
 areas=perc(text[0]);winds=perc(text[1])[:17]
 labels='Shongweni|KwaNdengezi|Dassenhoek|Winston Park / Gillitts|Summerveld|Assagay|Hillcrest|Alverstone|Kloof|Pinetown|Hammarsdale / Camperdown|Forest Hills / Waterfall|Queensburgh|Westville|Unspecified|Other'.split('|')
 windlabels='N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW Calm'.split()
 assert len(labels)==len(areas) and len(winds)==len(windlabels)
 assert all(label in ' '.join(text[0].split()) for label in labels)
 assert areas[3]=='28.5'and areas[6]=='44.7'and winds[9]=='22.5'and winds[-1]=='7.2'
 assert re.findall(r'(\d+)%',text[2].split('Hour\nRefinery,')[-1])[-6:]==['43','3','40','1','13','4']
 od={'Refinery':43,'Rotting rubbish':3,'Chemical':40,'Burning':1,'Sulphur':13,'Other':4}
 parts=[('area',46,'3-10',labels,areas,'figure_label'),('wind_direction',47,'3-11',windlabels,winds,'figure_label'),
 ('descriptor',48,'3-14',list(od),list(od.values()),'figure_label'),('hour',48,'3-13',[f'{x:02d}:00' for x in range(24)],hourly,'digitized_curve'),
 ('weekday',48,'3-13','Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split(),week,'digitized_bars')]
 groups=[];est=[]
 for k,page,fig,names,values,kind in parts:
  tab=groups if kind=='figure_label'else est
  total=round(sum(round(float(z),1)for z in values if not str(z).startswith('<')),1)
  for seq,(val,name)in enumerate(zip(values,names),1):
   bad=str(val).startswith('<')
   tab.append(dict(country='ZA',area='Upper Highway, eThekwini',start_date='2017-01-01',end_date='2017-05-31',
    dimension=k,level=name,category_order=seq,percentage=None if bad else round(float(val),1),
    printed_label=(str(val)+'%')if kind=='figure_label'else None,
    reading=kind,sum_of_numeric_percentage_labels_or_estimates=total,flag='literal_invalid_inequality'if bad else
    ('printed_total_above_100'if k=='descriptor'else 'digitized_total_below_100'if k=='hour'else 'rounded_or_partial' if k in ('area','wind_direction')else 'approximate'),
    pdf_page=page,figure=fig,source_id='za_uha',source_url=pdfs['uha']+'#page='+str(page)))
 ctocsv(S/'upper_highway_period.csv',[dict(country='ZA',area='Upper Highway, eThekwini',start_date='2017-01-01',end_date='2017-05-31',
    submissions=92497,unit='web_or_app_complaint',time_basis='submitted',independent_events=None,source_id='za_uha',pdf_page=46,source_url=pdfs['uha']+'#page=46')])
 ctocsv(S/'upper_highway_reported_shares.csv',groups)
 ctocsv(S/'upper_highway_digitized_time.csv',est)
 print([(r['dimension'],r['sum_of_numeric_percentage_labels_or_estimates'])for r in groups+est if r['category_order']==1])
def cape():
 doc=fitz.open("raw/south_africa/wcape.pdf")
 assert 'six (6) offensive odour' in ' '.join(doc[158].get_text().split())
 panels=[(159,0,'GRDM','Garden Route',100,2016,153,128.5),
 (160,0,'WCDM','West Coast',100,2016,239,163.3),
 (160,1,'CWDM','Cape Winelands',80,2016,161,126.5),
 (161,0,'CKDM','Central Karoo',30,2016,156,127.2),
 (161,1,'ODM','Overberg',3,2017,116,148.5),
 (162,0,'CCT','City of Cape Town',1400,2016,170,126.3)]
 out=[]
 for no,(page,ix,code,label,tick,yr,x0,stride) in enumerate(panels,1):
  obj=doc[page-1].get_images()[ix];px=fitz.Pixmap(doc,obj[0]);v=np.frombuffer(px.samples,dtype=np.uint8).reshape(px.height,px.width,px.n)
  r,g,b=v[:,:,:3].astype(float).transpose(2,0,1)
  dark=(r<78)&(r>10)&(g>49)&(g<110)&(b>91)&(b<160)&(b-r>45)&(b-g>20)
  gray=(r==b)&(r==g)&(r<247)&(r>135)
  ys=np.where(gray.sum(axis=1)>.62*px.width)[0];ys=ys[(ys>10)&(ys<px.height-10)]
  grids=[np.mean(a)for a in np.split(ys,np.where(np.diff(ys)>1)[0]+1) if len(a)]
  base=grids[-1];scale=tick/(base-grids[0])
  assert max(abs(np.diff(grids)-np.diff(grids).mean()))<2.1
  for year in range(yr,2025):
   idx=int(round(x0+stride*(year-yr)+4));strip=dark[:round(base),idx-2:idx+3]
   rows=np.where(strip.sum(axis=1)>=3)[0]
   approx=None;lo=None;hi=None;exact=None;flag='no_visible_odor_bar'
   if len(rows):
    top=int(rows.min())
    assert abs(rows.max()-base)<3 and (rows.max()-top+1)==len(rows)
    h=(base-top+.5)*scale
    approx=int(round(h));lo=max(0,math.floor(h-2.5*scale));hi=math.ceil(h+2.5*scale);flag='digitized_bar'
   if code=='WCDM' and year==2024:
    exact=6;assert approx==6;flag='also_reported_in_text_p159'
   if (code=='ODM'and year!=2022) or code=='CKDM' and year in (2016,2020,2021):
    assert not len(rows);exact=0;flag='printed_all_complaints_zero'
   out.append(dict(country='ZA',province='Western Cape',area_code=code,area=label,year=year,measure='offensive_odour_complaints',
     confirmed_count=exact,digitized_estimate=approx,reading_low=lo,reading_high=hi,flag=flag,source_id='za_wcape',
     pdf_page=page,figure='4-'+str(no),source_url=pdfs['wcape']+'#page='+str(page)))
  print(label,[i['digitized_estimate']for i in out if i['area_code']==code])
 assert len(out)==53
 ctocsv(S/'western_cape_complaints.csv',out)
if __name__=='__main__':uha();cape()
