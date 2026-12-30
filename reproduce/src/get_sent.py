from net import *
from lxml import html
import urllib.parse
ROOT_URL='https://sentx-ema.com.hk/'
def form():
 pg=get('sent/data_search_OM.php',ROOT_URL+'data_search_OM.php')
 t=html.fromstring(pg.read_bytes()).xpath('//form[@id="form3"]')[0]
 pm={s.get('name'):s.xpath('.//option')[0].get('value',s.xpath('.//option')[0].text)for s in t.xpath('.//select')}
 yr=[int(a)for a in t.xpath(".//select[@name='MYear']//option/text()")if a.strip().isdigit()]
 pm['Submit']='Search'
 return urllib.parse.urljoin(ROOT_URL,t.get('action')),pm,yr
def fetch(y):
 url,pm,years=form()
 assert y in years
 pm['MYear']=str(y)
 f=get(f'sent/odor_{y}.html',url,pm,tries=3,delay=.8,timeout=100)
 t=html.fromstring(f.read_bytes())
 print(y,pm,f.stat().st_size,len(t.xpath('//tr')))
 return t
def pages(t):
 m=re.search(r'resulted in (\d+) items in (\d+) pages\. Displaying items (\d+) to (\d+)',t.text_content())
 return tuple(map(int,m.groups()))
def getyear(y):
 z=fetch(y)
 n,np,s,e=pages(z)
 assert s==1 and e==20
 for i in range(2,np+1):
  u=next(u for u in z.xpath('//a/@href')if 'MPage='+str(i)+'&'in u and 'MSort=Date'in u)
  u=urllib.parse.urljoin(ROOT_URL,u)
  assert u.startswith(ROOT_URL+'show_data_OM.php?')
  def chk(p):
   a=html.fromstring(p.read_bytes())
   assert pages(a)==(n,np,1+20*(i-1),min(i*20,n))
   assert len(a.xpath('//tr[td]'))==min(20,n-20*(i-1))
  p=get(f'sent/odor_{y}_{i:03d}.html',u,timeout=55,delay=.75,tries=5,check=chk)
  z=html.fromstring(p.read_bytes())
  if i==np or i%10==0:print(y,n,i,np,flush=True)
if __name__=='__main__':
 for y in (map(int,sys.argv[1:])if sys.argv[1:]else sorted(form()[2],reverse=True)):
  getyear(y)
