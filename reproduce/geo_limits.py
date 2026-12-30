"""No-replacement review sample with an equal number per region and an explicit maximum per country/area.
Run python reproduce/geo_limits.py NEW_FOLDER
"""
import duckdb,sys,os,csv,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def quota(groups,k):
 # With a ceiling of a=1/k of the stratum, maximum feasible size m must satisfy
 # sum_j min(n_j, floor(m/k)) >= m in every stratum. Check the largest sizes first.
 bound=min(sum(x.values())for x in groups.values())//k
 floor=max(len(x)for x in groups.values())
 def feasible(c):return all(sum(min(c,t)for t in g.values())>=k*c for g in groups.values())
 # Feasibility for exactly k*c seats is monotone in c since min(c,t)/c is non-increasing.
 left,right=0,bound+1
 while right>left+1:
  mid=(right+left)//2
  if feasible(mid):left=mid
  else:right=mid
 # The optimum may be up to k-1 seats above the last feasible multiple of k.
 count=min(min(sum(min(left,t)for t in g.values())for g in groups.values()),k*(left+1)-1)
 if count<floor or left==0:return None
 assert all(sum(min(count//k,t)for t in g.values())>=count for g in groups.values())
 assert not feasible(left+1)
 return count
def run(folder):
 dst=Path(folder).resolve();dst.mkdir(exist_ok=False,parents=True)
 assert "'" not in dst.as_posix()
 os.chdir(ROOT)
 d=duckdb.connect()
 d.sql(f"set threads=1;set timezone='UTC';set temp_directory='{dst.as_posix()}/spill';set memory_limit='390MB';set preserve_insertion_order=true")
 d.sql("create view pool as select record_id,country,is_non_us,comparison_region from 'comparisons/weighted_reviews.parquet'")
 d.sql("""create temp table ranks as select *,sha256('smell-world-2|'||record_id)as draw,
 row_number()over(partition by country order by draw,record_id)as seq from pool""")
 d.sql("create view atlas as select *from 'all_observations.parquet'")
 rows=[];areg=[];diag=[];flags=[]
 for zone,sub in [('world',False),('non_us',True)]:
  where='where is_non_us'if sub else''
  for mode,k in [('six',2),('five',2),('area_2pct',50),('area_1pct',100)]:
   name=zone+'_'+mode
   gexpr='comparison_region'if mode=='six'else("if(comparison_region in ('Northern America','Latin America and the Caribbean'),'Americas',comparison_region)"if mode=='five'else"'All'")
   base=d.sql(f"select {gexpr},country,count(*)from pool {where} group by 1,2").fetchall()
   by=collections.defaultdict(dict)
   for reg,cc,n in base:by[reg][cc]=n
   target=quota(by,k)
   if target is None:
    flags.append({'scheme':name,'reason':'infeasible_with_all_eligible_areas','limiting_region':'Northern America','available_CA':by['Northern America']['CA'],'available_GL':by['Northern America']['GL']})
    continue
   d.sql(f"""create or replace temp table chosen as with a as(
    select record_id,{gexpr} as stratum,country,seq,draw from ranks {where})
    select *from a qualify row_number()over(partition by stratum order by seq,draw,record_id)<={target}""")
   z=d.sql("select stratum,country,count(*)from chosen group by 1,2 order by 1,2").fetchall()
   assert len(z)==len(base)and max(r[2]for r in z)<=target//k
   n=sum(q[2]for q in z)
   assert n==target*len(by)==d.sql("select count(distinct record_id)from chosen").fetchone()[0]
   info=dict(sample=name,strata=len(by),rows_per_stratum=target,area_ceiling_within_stratum=target//k,n=n,area_codes=len(z),largest_area=max(r[2]for r in z),
    largest_area_pct=round(100*max(r[2]for r in z)/n,5),us_rows=sum(m for g,c,m in z if c=='US'),effective_areas=round(n*n/sum(m*m for g,c,m in z),3))
   print(info,flush=True)
   diag.append(info)
   for g in sorted(by):
    picked=[(cc,n0)for group,cc,n0 in z if group==g]
    assert sum(c for _,c in picked)==target
    areg.append(dict(sample=name,stratum=g,eligible=sum(by[g].values()),areas=len(picked),selected=target,max_area_count=max(c for _,c in picked),
      max_area_pct=round(100*max(c for _,c in picked)/target,6)))
    for cc,c in picked:rows.append(dict(sample=name,stratum=g,country=cc,eligible=by[g][cc],selected=c))
   p=dst/(name+'.csv')
   q=f"select a.*,c.stratum as design_region from atlas a join chosen c using(record_id)order by c.stratum,c.country,c.seq"
   x=p.as_posix()+'.part'
   d.sql(f"copy ({q})to '{x}'(format csv,header true)")
   p.write_bytes(bytes.fromhex('efbbbf')+Path(x).read_bytes());Path(x).unlink()
   cond="and is_non_us='true'"if sub else''
   assert d.sql(f"""select count(*) from(select record_id from chosen except all
   select record_id from read_csv('{p.as_posix()}',all_varchar=true) where comparison_ok='true'
    and observation_type='consumer_review' {cond})""").fetchone()[0]==0
 assert len(diag)==7 and len(flags)==1
 for fname,xx in [('designs',diag),('by_area',rows),('by_stratum',areg),('constraint_check',flags)]:
  with (dst/(fname+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
   w=csv.DictWriter(f,fieldnames=xx[0].keys());w.writeheader();w.writerows(xx)
 d.close()
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('Usage: python reproduce/geo_limits.py NEW_FOLDER')
 run(sys.argv[1])
