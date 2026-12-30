"""NSW EPA814 public register. Extract only structured fields and tags, not free text, names or addresses."""
from core import *
import pymupdf as fitz
from ontology import put,find_terms
from get_nsw import URL
def stream():
 with fitz.open(RAW/'nsw/register.pdf') as book:
  assert len(book)==10
  for pn,page in enumerate(book,1):
   words=page.get_text('words')
   ids=[x for x in words if 50<=x[0]<75 and re.fullmatch(r'C?REF-NO-\d+',x[4])]
   assert ids and len(ids)==len([x for x in words if 104<x[0]<126 and '/' in x[4]])
   prev=55.3 if pn==1 else 0
   for row in ids:
    y=row[1]
    assert y>prev
    ws=[x for x in words if prev+1<x[1]<y+1]
    def text(a,b):
     return ' '.join(x[4] for x in ws if a<=x[0]<b)
    yield {'id':row[4],'page':pn,'kind':text(77,104),'notified':text(104,141),'details':text(141,283.7),'event':text(283.7,318),'end':text(318,357.5),'area':text(357.5,408.7)}
    prev=y
def parse(s):
 if s=='':return None
 return dt.datetime.strptime(s,'%d/%m/%Y %H:%M')
SIGNAL=re.compile(r'\b(?:odou?rs?|odou?rous|malodou?r(?:ous)?|olfactory|smell(?:y|s|ed|ing)?|smelt|stench|stenchy|foul[- ]smelling|stink\w*|stank|stunk|reek\w*|rotten eggs?|whiff|stanch)\b')

def register():
 refs=[]
 for x in stream():
  t=textnorm(x['details'])
  if not SIGNAL.search(t):continue
  assert x['area'] in ('GOULBURN MULWAREE','QUEANBEYAN-PALERANG REGIONAL')
  n=parse(x['notified']);d=parse(x['event']);end=parse(x['end'])
  r=dict(source_id='nsw_epa814',record_id=rid('nsw',x['id']),observation_type='government_case',country='AU',area=x['area'].title(),location_basis='case_administrative_area',odor_status='odor_text_case',native_category=x['kind'],extraction_rule='notification_detail_cue',evidence_language='en',quality_flags='selected_register|no_coordinates|zone_unspecified')
  stamp(r,n,None,'minute','case_notified')
  def printed(x):return x.isoformat(timespec='minutes') if x else None
  note=[]
  if d:
   if d>n:note.append('event_after_notification')
   if d.time()==dt.time():note.append('midnight_treated_as_date')
   if end and d>end:note.append('end_before_start')
   if d<=n:
    r.update(year=d.year,month=d.month,day=d.day,time_precision='day')
    if d.time()!=dt.time():r.update(hour=d.hour,time_precision='minute',time_of_day=tod(d.hour))
    flag(r,'reported_event_start')
   else:flag(r,'candidate_time_withheld')
  for item in note:flag(r,item)
  if re.search(r"\b(?:cannot|can.t|not|no|didn.t|never|without)\b[^.]{0,25}\b(?:smell\w*|odou?rs?|stench|stink\w*)\b",t):flag(r,'negation_in_description')
  refs.append(dict(record_id=r['record_id'],pdf_page=x['page'],notified_as_printed=printed(n),event_start_as_printed=printed(d),event_end_as_printed=printed(end),clock_zone='unspecified',quality_flags='|'.join(note)))
  # Use only nearby descriptive words and preserve uncertainty about sources.
  terms=[]
  for m in SIGNAL.finditer(t):
   l=t[max(0,m.start()-30):m.start()].split('.')[-1];rr=t[m.end():m.end()+30].split('.')[0]
   txt=l+m[0]+rr
   if not re.search(r"\bno (?:foul )?$|not $",l):
    tags=find_terms(txt,len(l),len(l)+len(m[0]))
    if tags:terms.append(tags[0])
  if 'sulfur_rotten_egg' in terms:terms=['sulfur_rotten_egg']+[a for a in terms if a not in ('decay','sulfur_rotten_egg')]
  yield put(r,terms)
 assert len(refs)==456
 ctocsv(OUT/'metadata/nsw_notification_times.csv',refs)
if __name__=='__main__':export(register(),'nsw_epa814')
