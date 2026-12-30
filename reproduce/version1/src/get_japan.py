from net import *
import pymupdf as fitz
REF='https://www.env.go.jp/air/akushu/index.html'
reports='000384695 000295622 000203248 000118113 900396301 900396291 900396280 900396274 900399449 900397302 900397299 h25report%20 900397491 900397372'.split()
def pdfcheck(p):
 with fitz.open(p,filetype='pdf') as d:assert len(d)>8
if __name__=='__main__':
 for y,b in zip(range(2024,2010,-1),reports):
  u='https://www.env.go.jp/'+('air/akushu/' if b.startswith('h') else 'content/')+b+'.pdf'
  try:
   p=get('jp/'+str(y)+'.pdf',u,check=pdfcheck,delay=1.5,timeout=120)
   log('japan',str(y)+' '+str(p.stat().st_size))
  except Exception as e:log('japan','FAILED '+str(y)+' '+str(e)[:100])
