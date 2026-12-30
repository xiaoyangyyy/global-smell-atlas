from get_wbddi import *
from lxml import etree,html
def page(k,vid):
 t=etree.parse('raw/wb/meta/'+str(k)+'.xml')
 v=t.find('.//{*}var[@ID="V'+str(vid)+'"]')
 name=v.get('name');f=v.get('files')
 url=f'https://microdata.worldbank.org/catalog/{k}/variable/{f}/V{vid}'
 return get(f'wb/vars/{k}_{vid}.html',url,params={'name':name},delay=1.4,tries=2,timeout=35)
def show(k,vid):
 p=page(k,vid)
 tree=html.fromstring(p.read_bytes())
 tables=tree.xpath('//table')
 print(k,vid,len(tables),[(' '.join(r.text_content().split()))[:325] for r in tables[-2:]],flush=True)
if __name__=='__main__':
 for k,v in [(8300,145),(8300,146),(8300,147),(2232,2656),(2232,2778),(69,5619),(4282,805)]:
  try:show(k,v)
  except Exception as ex:print(str(ex)[:90])
