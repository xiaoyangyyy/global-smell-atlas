"""Download openwashdata source CSV files. Keep household data in the private staging area."""
from net import *
def dataset(k):
 return get('wash/'+k+'.csv','https://raw.githubusercontent.com/openwashdata/'+k+'/main/inst/extdata/'+k+'.csv',check=tabcheck,timeout=70)
if __name__=='__main__':
 for k in sys.argv[1:]or ['cleanteamghana']:
  try:print(k,dataset(k).stat().st_size)
  except Exception as ex:print(k,str(ex)[:88])
