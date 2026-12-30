from net import *
import gzip
def parse(b):
 try:return b.decode('utf-8')
 except UnicodeDecodeError:return b.decode('cp1252','replace')
def stream(table):
 with gzip.open('raw/geograph/gridimage_'+table+'.tsv.gz') as f:
  heads=f.readline().strip().decode().split('\t')
  log('gb',str(heads))
  for line in f:yield line.rstrip(b'\n\r').split(b'\t')
def run():
 pat=re.compile(rb'\b(?:smell(?:s|y|ier|ing|ed)?|smelt|odou?rs?|aroma(?:s|tic)?|stink(?:s|y|ing)?|stench|stank|fragranc\w*|whiff|scent(?:s|ed)?|reek\w*)\b')
 hits={};n=0
 for row in stream('text'):
  n+=1
  if pat.search(row[2].lower()):hits[row[0]]=parse(row[2])
 log('gb',f'captions screened {n}, candidates {len(hits)}')
 keep={}
 for row in stream('base'):
  if row[0] in hits or pat.search(row[3].lower()):
   r=[parse(b) for b in row]
   keep[row[0]]={'photo':r[0],'photographer':r[2],'title':r[3],'status':r[4],'taken':r[5],'lat':r[9],'lon':r[10],'caption':hits.get(row[0],'')}
 for r in stream('extra'):
  if r[0] in keep:keep[r[0]]['submitted']=parse(r[2])
 Path('tmp/geo_preview.json').write_text(json.dumps(list(keep.values()),ensure_ascii=False),encoding='utf8')
 log('gb',f'joined {len(keep)}')
if __name__=='__main__':run()

