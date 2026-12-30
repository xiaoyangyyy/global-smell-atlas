"""Only named, open, anonymized CSV and accompanying variable syntax. Never request restricted survey microdata."""
from net import *
FILES={'mz.csv':'2442/5/Sanqol_moz_2019_OA_dataset.csv'}
BASE='https://datacompass.lshtm.ac.uk/id/eprint/'
def run():
 for fn,path in FILES.items():
  try:
   p=get('wash/'+fn,BASE+path,check=tabcheck if fn.endswith('.csv')else None,tries=2,delay=.7,timeout=45)
   print(fn,p.stat().st_size)
  except Exception as ex: print(str(ex)[:106])
if __name__=='__main__':run()
