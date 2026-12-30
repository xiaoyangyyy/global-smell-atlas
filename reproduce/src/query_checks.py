from common_world import *
def check():
 p=OUT.resolve()
 os.chdir(p)
 db=duckdb.connect()
 db.sql("set threads=1;set memory_limit='350MB'; set temp_directory='../tmp/sqldisk'")
 sql=Path('queries.sql').read_text(encoding='utf-8-sig')
 log=[]
 for idx,qu in enumerate(db.extract_statements(sql)):
  rs=db.execute(qu.query)
  a=rs.fetchall()
  if idx<2:continue
  assert a,idx
  print(idx-1,len(a),str(a[0])[:146],flush=True)
  log.append(dict(query=idx-1,rows_returned=len(a),columns=[r[0]for r in rs.description]))
 assert len(log)==12
 assert [v['rows_returned']for v in log[:4]]==[1,7,12,60]
 assert log[5]['rows_returned']==9 and log[6]['rows_returned']==12 and log[9]['rows_returned']==9 and log[10]['rows_returned']==26 and log[11]['rows_returned']==4
 db.close()
 Path('metadata/query_checks.json').write_text(json.dumps(log,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
if __name__=='__main__':check()
