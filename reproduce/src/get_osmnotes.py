"""Download only the official notes export for a local multilingual screen. The source is mutable."""
from net import *
def download():
 u='https://planet.openstreetmap.org/notes/planet-notes-latest.osn.bz2'
 tag=get('osm/notes.md5',u+'.md5',timeout=25)
 def check(p):
  assert p.stat().st_size>100000000
  with p.open('rb')as h:d=hashlib.file_digest(h,'md5').hexdigest()
  assert d.lower()==tag.read_text().split()[0].lower()
 p=get('osm/notes.osn.bz2',u,timeout=100,tries=3,headers={'User-Agent':'SmellAtlasResearch/2.0 (one-time download of published feed)'},check=check)
 print(p,p.stat().st_size,sha(p),flush=True)
if __name__=='__main__':download()
