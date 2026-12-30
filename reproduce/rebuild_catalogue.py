"""Rebuild the per-area catalogue from the full release, offline. Python 3.11 and DuckDB 1.4.2."""
from pathlib import Path
import argparse, os, tempfile, duckdb, shutil

ROOT = Path(__file__).resolve().parents[1]
def rebuild(output):
    out = output.resolve().as_posix()
    if "'" in out:
        raise ValueError("Choose a path without apostrophes.")
    os.chdir(ROOT)
    with duckdb.connect() as db:
        db.sql("SET threads=1; SET memory_limit='400MB'; SET timezone='UTC'; SET preserve_insertion_order=false")
        db.sql(f"SET temp_directory='{out}/spill'")
        db.sql("create view observations as select * from 'all_observations.parquet'")
        db.sql("""
        create temp table draws as
        with y as (
          select country,source_id,record_year,record_id,sha256('smell-catalog-1|' || record_id) t,
                 row_number() over (partition by country,source_id,record_year order by t,record_id) as round_y
          from observations where country is not null
        ), s as (
          select *,row_number() over (partition by country,source_id order by round_y,t,record_id) as round_s
          from y qualify round_s<=100
        )
        select record_id,row_number() over (partition by country order by round_s,t,record_id) as within_area
        from s qualify within_area<=100
        """)
        db.sql("""
        create temp table catalogue as
        select o.*,k.within_area,a.un_member,a.account_only,a.main_n as area_records_total
        from observations o join draws k using(record_id)
        join read_csv_auto('statistics/area_evidence.csv',header=true) a using(country)
        """)
        db.sql("create view original as select * from 'catalogue/area_cap100.parquet'")
        for left,right in [('original','catalogue'),('catalogue','original')]:
            assert db.sql(f"select count(*) from(select * from {left} except all select * from {right})").fetchone()==(0,)
        sort=' order by comparison_region,country,within_area'
        db.sql(f"""copy (select * from catalogue {sort}) to '{out}/area_cap100.parquet' (format parquet,compression zstd)""")
        for name,predicate,target in [('area_cap100','true',8550),('area_cap100_non_us','is_non_us',8442),
                                     ('one_per_area','within_area=1',250),('un_members_one_each','within_area=1 and un_member',193)]:
            q=f"select * from catalogue where {predicate} {sort}"
            db.sql(f"""copy ({q}) to '{out}/{name}.tmp' (format csv,header true)""")
            tmp=output/(name+'.tmp')
            with tmp.open('rb') as src, (output/(name+'.csv')).open('wb') as dest:
                dest.write(bytes.fromhex('efbbbf'))
                shutil.copyfileobj(src,dest)
            tmp.unlink()
            assert db.sql(f"select count(*),count(distinct record_id) from ({q})").fetchone()==(target,target)
            assert db.sql(f"""select count(*) from (select * from read_csv_auto('catalogue/{name}.csv',all_varchar=true)
                except all select * from read_csv_auto('{out}/{name}.csv',all_varchar=true))""").fetchone()==(0,)
            print("Matched",name,target,flush=True)
    print("OK. All four catalogue samples agree.")

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,help="New folder to keep rebuilt catalogue")
    out=ap.parse_args().out
    if out:
        out.mkdir(parents=True,exist_ok=False)
        rebuild(out)
    else:
        with tempfile.TemporaryDirectory() as scratch:
            rebuild(Path(scratch))
