"""Small scoped GBIF searches for herbarium context in Africa, South America, and Asia. Do not use species' common names."""
from net import *
REG=['AFRICA','ASIA','SOUTH_AMERICA']
WORDS=['fragrant','scented','scent','fragrance','smell','smells','odour','odor']
def grab(word):
 root='https://api.gbif.org/v1/occurrence/search';offset=0
 while True:
  pm=dict(q=word,continent=REG,hasCoordinate='true',hasGeospatialIssue='false',basisOfRecord='PRESERVED_SPECIMEN',kingdomKey=6,year='1900,2026',limit=300,offset=offset)
  def verify(p):
   obj=json.loads(p.read_bytes())
   assert obj['limit']==300 and obj['offset']==offset
   for v in obj['results']:
    assert v.get('continent')in REG and v.get('kingdomKey')==6 and v.get('basisOfRecord')=='PRESERVED_SPECIMEN'
  p=get(f'gb/herb_{word}_{offset:05}.json',root,pm,tries=3,timeout=120,delay=1.0,check=verify,headers={'User-Agent':'GlobalSmellAtlas/2 (small herbarium metadata research sample)'})
  data=json.loads(p.read_bytes())
  offset+=len(data['results'])
  if not data['results']or data['endOfRecords']or offset>=10500:break
 log('gb',f"{word} {offset} records, last reported size {data['count']}")
if __name__=='__main__':
 for q in sys.argv[1:] or WORDS:
  try:grab(q)
  except requests.HTTPError as ex:
   if ex.response.status_code in (403,429):break
   raise
