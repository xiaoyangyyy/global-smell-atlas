from get_voy import *
from lxml import etree
import bz2
KEYS=re.compile(r"\b(?:smell(?:s|y|ing|ed)?|smelt|stink(?:s|y|ing)?|stank|stench|odou?r(?:s|ous)?|aromas?|scents?|scented|pungent|fragrant|fragrance|malodou?rous|reeks?|reeking|perfumed)\b",re.I)
PARENT=re.compile(r'\{\{\s*(?:ispartof|ispart of|partof|is part of)\s*\|\s*([^\|\}\n\<]+)',re.I)
GEO=re.compile(r'\{\{\s*geo\s*\|\s*(-?\d+\.?\d*)\s*\|\s*(-?\d+\.?\d*)',re.I)
def stage(lang='en'):
 f=fetch(lang);n=0;articles={};candidates=[]
 with bz2.open(f,'rb')as stream:
  for _,node in etree.iterparse(stream,events=('end',),tag='{*}page',huge_tree=True):
   if node.findtext('{*}ns')=='0' and node.find('{*}redirect') is None:
    rev=node.find('{*}revision')
    a=rev.findtext('{*}text')or''
    title=node.findtext('{*}title')
    parent=PARENT.search(a)
    geo=GEO.search(a)
    articles[title]=[parent[1].strip() if parent else '',[float(t)for t in geo.groups()]if geo else []]
    if KEYS.search(a):
     for line in a.splitlines():
      for m in KEYS.finditer(line):
       seg=re.sub(r'\s+',' ',line[max(0,m.start()-102):m.end()+105]).strip()
       candidates.append(dict(title=title,page_id=node.findtext('{*}id'),revision=rev.findtext('{*}id'),revision_utc=rev.findtext('{*}timestamp'),term=m.group(),context=seg))
    n+=1
   node.clear()
   while node.getprevious() is not None:del node.getparent()[0]
 for j,x in enumerate(candidates):
  a=x['title'];chain=[]
  for i in range(14):
   p=articles.get(a,[''])[0]
   if not p or p in chain:break
   chain.append(p);a=p
  x.update(number=j,parents=chain,geo=articles[x['title']][1])
 print(n,len(candidates))
 Path('tmp/voy_'+lang+'.json').write_text(json.dumps(candidates,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':stage()
