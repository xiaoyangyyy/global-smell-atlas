from get_weather import tri
from net import *
if __name__=='__main__':
 for y in range(2025,2009,-1):
  try:
   p=tri(y);log('tri',f'{y} {p.stat().st_size}')
  except Exception as e:log('tri',str(e)[:180])

