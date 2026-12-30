"""One sequential local pass over the official Notes XML dump. Only candidate note text, no account fields, is staged for review."""
from core import *
from lxml import etree as et
import bz2,ahocorasick,html
STEMS="""smell odour malodor malodour odour stench stink stank stunk reek smelt odor fragrance fragrant aroma foul.sm stinky
malos.olor mal.olor malos.olo mal.ole apest huele hedor maloliente olor.a olor.de olores pestil olía oloroso olia.a
cheir fedor fedid mau.cheir esgoto.fed
odeur puanteur sent.mauvais sent.très sent.le. pue. ça.pue nauséabond nauseabond nauséabond parfumé
puzza puzzol cattivo.odore
geruch gestank riecht roch.nach stinkt stinken müffel geur ruikt stonk
zapach śmierdz smród zápach pachne zapachy lukt lukter doft lugt büdös büdö miros rossz.szag μυρω μυρι
запах воня вонь пахне смерд смрад аромат смерді тхне неприємн зловон koku kokuy kokuş
ריח ريحة رائحة روائح رائحه ريحه بوی بدبو बदबू गंध सुगंध गन्ध दुर्गंध দুর্গন্ধ गंध नாற்றம்
harufu kunuka ivumba stank reuk slegte.reuk
异味 異味 臭味 恶臭 惡臭 臭气 臭氣 气味 氣味 香味 花香 腥味 油烟味 焦味 很臭 发臭 發臭 難聞 难闻
匂い におい 臭い 悪臭 ニオイ 香り 냄새 악취 향기 กลิ่น เหม็น mùi hôi wangi bau.busuk bau.tidak berbau mabaho mabango amoy""".split()
def scan():
 A=ahocorasick.Automaton()
 for term in sorted(set(v.replace('.',' ')for v in STEMS)):A.add_word(term,1)
 A.make_automaton()
 wd=Path('tmp/osm_priv.parquet');audit=collections.Counter()
 schema=pa.schema([('id',pa.int64()),('ordinal',pa.int32()),('latitude',pa.float64()),('longitude',pa.float64()),('date',pa.string()),('text',pa.string())])
 keep=[]
 with bz2.open('raw/osm/notes.osn.bz2','rb')as inp,pq.ParquetWriter(wd,schema,compression='zstd')as w:
  prefix=b'';prev=0
  while True:
   block=inp.read(4*1024*1024)
   if not block:break
   *notes,prefix=(prefix+block).split(b'</note>')
   audit['all_notes']+=len(notes)
   for q in notes:
    v=q.decode('utf8')
    # Do not let account names count as observations.
    if not any(A.iter(v.lower())):continue
    x=et.fromstring((v[v.index('<note '):]+'</note>').encode('utf8'),parser=et.XMLParser(resolve_entities=False,no_network=True))
    for j,y in enumerate(x):
     if y.tag!='comment'or not y.text or y.get('action')in ['hidden','hide']:continue
     stamp=y.get('timestamp','')
     if not '2013-01-01'<=stamp[:10]<='2026-12-29':continue
     t=textnorm(y.text)
     if not any(A.iter(t)):continue
     audit['candidate_comments']+=1
     if not 4<=len(t)<=1350:continue
     keep.append(dict(id=int(x.get('id')),ordinal=j+1,latitude=float(x.get('lat')),longitude=float(x.get('lon')),date=stamp,text=t))
     audit['retained_to_check']+=1
   if len(keep)>5000:
    w.write_table(pa.Table.from_pylist(keep,schema=schema));keep=[]
   if audit['all_notes']//1000000>prev:
    prev=audit['all_notes']//1000000;log('osm',str(dict(audit)))
  assert b'</osm-notes>'in prefix
  if keep:w.write_table(pa.Table.from_pylist(keep,schema=schema))
 Path('tmp/osm_counts.json').write_text(json.dumps(audit),encoding='utf8')
 print(audit)
if __name__=='__main__':scan()
