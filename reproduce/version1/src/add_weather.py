from get_weather import *
if __name__=='__main__':
 for k in ('SFB','TTD','CYYC','CYVR'):
  try:
   p=wx(k,2010 if len(k)==4 else 2016,2027)
   with p.open() as f:print(k,p.stat().st_size,next(f)[:50],next(f,'empty')[:65])
  except Exception as e:print(k,str(e)[:180])
