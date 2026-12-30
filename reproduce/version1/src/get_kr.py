"""Published Korean national table. Read its HWPX (ZIP/XML) table as data."""
from core import *
import zipfile
import xml.etree.ElementTree as ET
REF='https://www.mcee.go.kr/home/web/public_info/read.do?condition.deleteYn=N&condition.publicInfoMasterId=2&maxIndexPages=10&maxPageItems=10&menuId=10123&pagerOffset=0&publicInfoId=1395'
URL='https://www.mcee.go.kr/home/file/readDownloadFile.do?fileId=278490&fileSeq=1'
def fetch():
 return get('kr/mcee_20260708.hwpx',URL,check=lambda p:zipfile.ZipFile(p).getinfo('Contents/section0.xml'),tries=5,timeout=50)
def parse(f):
 with zipfile.ZipFile(f)as z:
  xml=ET.fromstring(z.read('Contents/section0.xml'))
  for tbl in xml.findall('.//{*}tbl'):
   rows=[]
   for tr in tbl.findall('{*}tr'):
    row=[]
    for tc in tr.findall('{*}tc'):
     row.append(' '.join(''.join(el.text or '' for el in tc.findall('.//{*}t')).split()))
    if row:rows.append(row)
   yield rows

if __name__=='__main__':fetch()
