from net import *
pdfs={"uha":"https://www.upperhighwayair.co.za/wp-content/uploads/2018/02/48557_UHA-AQIA_20171116_FINAL-LFR-compressed2-1-65.pdf","wcape":"https://www.westerncape.gov.za/eadp/files/wcg-blob-files?file=2026-03%2Fsoar-2024_final-version-march-2024.pdf&type=file"}
def run():
 for k,u in pdfs.items():
  if sys.argv[1:] and k not in sys.argv[1:]:continue
  try:
   f=get('south_africa/'+k+'.pdf',u,timeout=100,tries=3)
   print(k,f.stat().st_size,f.open('rb').read(5))
  except Exception as e:print(k,str(e)[:115])
if __name__=='__main__':run()
