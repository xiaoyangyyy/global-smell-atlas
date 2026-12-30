from net import *
import pymupdf as fitz
URL='https://majorprojects.planningportal.nsw.gov.au/prweb/PRRestService/mp/01/getContent?AttachRef=SUB-52389225%2120221213T070014.533+GMT'
def check(p):
 with fitz.open(p,filetype='pdf')as doc:assert len(doc)>3
if __name__=='__main__':
 p=get('nsw/register.pdf',URL,tries=2,timeout=110,check=check)
 with fitz.open(p)as d:print(len(d),p.stat().st_size)

