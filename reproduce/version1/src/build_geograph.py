from core import *
from classify import extract,CUE,context,geo_experience,test_cue
from spatial import locate
from html import unescape
def gb():
 with open('src/caption_qa.csv',encoding='utf-8-sig')as f:checked={v['record_id']:v for v in csv.DictReader(f)}
 credit=[];pts=[];seen=set();same=0;miss=0
 for v in json.load(open('tmp/geo_preview.json',encoding='utf8')):
  text=textnorm(unescape(v['caption'].replace('\\n','。').replace('\\r','。')))
  if not text:continue
  if re.search(r"\b(?:smelt(?:ing)?[ -](?:mills?|houses?|works?|mines?|house|flue|millpond|shops?|millstones?|kilns?|sands?|bay|road|quarry|house|brick|furnace|bridge|chimney|slags?|leat|cottage|hill)|reeks|whiff of history|smell the roses|macgillycuddy|metal smelt|lead.{0,18}smelt|smelt.{0,18}(?:ores?|mine|lead|leadworks|ingot|copper|furnace|metal|trout|fish)|furnace|smell[- ]?o[- ]?vision|smell of success|smells like teen spirit|scent of history)\b",text):continue
  if len(text)>1800:continue
  if re.search(r'(?:\b(?:poetry|lyrics?|verse|vicar wrote|wrote in|steam age|in his book|his memoirs|quoted|quote|extract from|song|prose|advertisement|wartime|historic re-enactment|re-create|from the book|folklore|inscription|words of|remembering|reminiscing|history of|the story|interviewed|senses of|senses|blindfolded|sensor\w*|ground-breaking|tour (?:of|with)|years? ago|memories of|in my childhood|back then|in those days|could almost smell|traditionally|nostalgic|smell-o-vision)\b|[1][6789]\d{2})',text):continue
  tags=extract(text,geograph=True)
  if not tags or not v.get('submitted') or v['submitted'].startswith('0000'):continue
  if v['submitted'][:10]>='2026-12-30':continue
  if not v['photographer'].strip():miss+=1;continue
  if v['status'] not in ['accepted','geograph']:continue
  snippets=[]
  for match in CUE.finditer(text):
   a,w,b=context(text,match)
   if match.lastgroup=='en' and test_cue(a,w,b,'en') and geo_experience(a+w+b):
    snippets.append(re.sub(r'\W+',' ',a[-28:]+w+b[:38]).strip())
  if not snippets:continue
  sig=(v['photographer'],v['taken'],snippets[0])
  if sig in seen:same+=1;continue
  seen.add(sig)
  pts.append(dict(latitude=float(v['lat']),longitude=float(v['lon']),tags=tags,v=v))
 locate(pts)
 for el in pts:
  v=el['v'];rec=rid('gb',v['photo'])
  qa=checked.get(rec)
  if not qa or qa['decision']!='retain':continue
  r=dict(source_id='geograph',record_id=rec,observation_type='community_caption',country=el['country'],city=el['city'],location_basis='photo_subject_'+el['geo_rule'],verification=v['status'])
  stamp(r,v['submitted'],None,'second','post_submission')
  coords(r,el['latitude'],el['longitude'],3)
  r.update(el['tags'])
  if not el['country']:flag(r,'unresolved_country')
  r['extraction_rule']='caption_context_reviewed'
  if qa['odor_correction']:
   from ontology import put
   r.pop('additional_odors',None)
   put(r,[qa['odor_correction']]);flags=[v for v in (r.get('quality_flags') or '').split('|') if v!='no_specific_odor_term']
   r['quality_flags']='|'.join(flags) or None
  credit.append(dict(record_id=rec,work='Geograph '+v['photo'],credit=v['photographer'],url='https://www.geograph.org.uk/photo/'+v['photo'],photo_date_as_supplied=v['taken'] if v['taken']!='0000-00-00' else '',license='CC BY-SA 2.0',modification='Derived odor tags, dates and rounded georeference. No photograph or caption reproduced.'))
  yield r
 ctocsv(OUT/'metadata/geograph_attribution.csv',credit)
 log('gb',f'Identical author + photo date + first odor phrase excluded {same}, credit missing {miss}')
if __name__=='__main__':export(gb(),'geograph')
