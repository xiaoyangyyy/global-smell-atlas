"""Review local Notes candidates. Place labels, shop names and normal map edits are not observations."""
from common_world import *
from spatial import locate
import re
LANG={
'en':r'\b(?:smell(?:y|s|ed|ing)?|smelt|odou?rs?|malodou?r\w*|stench|stinks?|stank|stunk|stinky|stinking|reeks?|reeking|reeked|fragranc\w*|fragrant)\b',
'es':r'\b(?:huele[n]?|olía|apest\w*|maloliente\w*|olores|(?:mal|buen|fuerte|feo|mucho|un) olor|olor (?:a|de)|hedor\w*|pestilencia)\b',
'pt':r'\b(?:(?:mau |mal )?cheiro(?:s|so|sa)?|cheira\w*|fedor\w*|fedid[oa]s?)\b',
'fr':r'\b(?:odeurs?|puanteur|pu[eé](?:nt)?|sent (?:très|le|mauvais|fort)|nauséabond\w*|parfumé\w*)\b',
'it':r'\b(?:puzza\w*|puzzol\w*|cattiv\w* odor\w*|odori|odore)\b',
'de':r'\b(?:\w*geruch\w*|\w*gestank|riecht|roch nach|stinkt|stinken\w*|müffel\w*)\b',
'nl':r'\b(?:geur\w*|ruikt|stonk)\b','pl':r'\b(?:zapach\w*|śmierdz\w*|smród)\b','cs_sk':r'\b(?:zápach\w*|pachne\w*)\b',
'nordic':r'\b(?:lukt\w*|doft\w*|lugt\w*)\b','ro':r'\bmiros\w*\b','hu':r'\bbüdös\w*\b','el':r'\b(?:μυρω\w*|μυρί\w*)\b',
'slavic':r'\b(?:запах\w*|воня\w*|вонь\w*|пахне\w*|смерд\w*|смрад\w*|аромат\w*|тхне|зловон\w*)\b',
'tr':r'\b(?:koku(?:su|yor|lar|ları)?|kokuş\w*)\b',
'zh':r'异味|異味|臭味|恶臭|惡臭|臭气|臭氣|气味|氣味|香味|花香|腥味|油烟味|焦味|很臭|发臭|發臭|難聞|难闻',
'ja':r'匂い|におい|臭い|悪臭|ニオイ|香り','ko':r'냄새|악취|향기','th':r'กลิ่น|เหม็น','vi':r'\bmùi|hôi\b',
'id_ms':r'\b(?:bau (?:busuk|tidak)|berbau)\b','tl':r'\b(?:mabaho|mabango|amoy)\b','sw':r'\b(?:harufu|kunuka)\b','zu':r'\bivumba\b',
'ar':r'(?:^|[\s.,،])(?:ال)?(?:ريحة|رائحة|روائح|رائحه|ريحه)\b','hi':r'बदबू|गंध|सुगंध|गन्ध|दुर्गंध|দুর্গন্ধ|நாற்றம்','fa':r'بدبو|بوی','he':r'ריח'}
CUE=re.compile('|'.join('(?P<'+k+'>'+p+')'for k,p in LANG.items()))
repl=re.compile(r"https?://\S+|@\S+|\S+@\S+|(?:\+?\d[ \-.)]?){4,}|\b[\w]+(?:_+[a-z]+)+\b")
def stage():
 wd=Path('tmp');records=[]
 for r in pq.read_table(wd/'osm_priv.parquet').to_pylist():
  t=r['text']
  s=re.sub(r'https?://\S+', ' ',t)
  m=CUE.search(s)
  if not m:continue
  if any(z in s for z in ['<osmcha','mapcomplete.org','automated import','streetcomplete quest']):continue
  if not -90<r['latitude']<90 or not -180<=r['longitude']<=180 or (abs(r['latitude'])+abs(r['longitude']))<.0001:continue
  if m.lastgroup=='en'and re.search(r'\b(?:smell[s]? (?:like |of )(?:a |an )?(?:bug|mistake|error|scam|import|bot|spam|vandal|duplicate|bad edit|fake)|smelt(?:s)? (?:road|lane|street|drive|place)|smell (?:road|hill|lane|street|drive|shop)|(?:lane|rue|st|saint|village|ulitsa) (?:smelt|smell))\b',s):continue
  k=rid('osm',r['id']);r.update(lang=m.lastgroup,record_id=k,pre=repl.sub('…',s[max(0,m.start()-45):m.end()+45]))
  records.append(r)
 print('Raw labels',len(records),collections.Counter(x['lang']for x in records))
 locate(records)
 keep=[]
 for q in records:
  if not q.get('country')or q['country']in US or q['country']not in area_map():continue
  keep.append(q)
 keep.sort(key=lambda r:(r['lang'],r['country'],r['id'],r['ordinal']))
 pq.write_table(pa.Table.from_pylist(keep),wd/'osm_candidates.parquet',compression='zstd')
 print('review',len(keep),len(set(x['country']for x in keep)),collections.Counter(x['lang']for x in keep))
if __name__=='__main__':stage()
