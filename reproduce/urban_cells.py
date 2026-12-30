"""Geographic browsing layer for populated places. Uses published coordinates only.
Run at the release root: python reproduce/urban_cells.py [--out NEW_FOLDER] [--gis]
"""
from pathlib import Path
import argparse,csv,os,hashlib,struct,sqlite3,json,shutil,tempfile
import pyarrow as pa
import pyarrow.parquet as pq
import numpy as np
import pyproj
import duckdb
ROOT=Path(__file__).resolve().parents[1]
GRID_CRS='ESRI:54009'
def grid(lon,lat):
    # Origin, 1 km resolution and zero-based array convention of GHS-SMOD 2020.
    transformer=pyproj.Transformer.from_crs(4326,GRID_CRS,always_xy=True)
    x,y=transformer.transform(lon,lat)
    cols=np.floor((np.asarray(x)+18041000)/1000).astype('int32')
    rows=np.floor((9000000-np.asarray(y))/1000).astype('int32')
    assert np.all((0<=cols)&(cols<36082)&(0<=rows)&(rows<18000))
    return cols,rows

def prepare(db):
    db.sql("""create view atlas as select *from 'all_observations.parquet'""")
    db.sql("""create view urban as select * from atlas where spatial_scope='coarsened_point'
         and country is not null and ghsl_2020>=21""")
    points=db.sql("""select distinct longitude,latitude from urban""").fetchnumpy()
    gx,gy=grid(points['longitude'],points['latitude'])
    db.register('xy_index',pa.table(dict(**points,ghsl_col=gx,ghsl_row=gy)))
    db.sql("""create temp table candidates as select record_id,country,ghsl_col,ghsl_row,ghsl_2020,source_id,
        observation_type,record_year,comparison_ok,odor_status,
        case when comparison_ok then 1 when observation_type='nature_note' and odor_status='text_mention' then 2 else 3 end as tier
        from urban inner join xy_index using(longitude,latitude)""")
    db.unregister('xy_index')
    assert db.sql("select count(*),count(distinct country)from candidates").fetchone()==(980716,153)
    print('Urban input checked',flush=True)
    db.sql("""create temp table cells as select country,ghsl_col,ghsl_row,
        arg_min(record_id,struct_pack(priority:=tier,tie:=sha256('smell-cell-1|'||record_id),rid:=record_id)) as record_id,
        count(*) as cell_n, count(distinct source_id) as cell_sources, countif(comparison_ok)::BIGINT as cell_screened_n,
        countif(observation_type='consumer_review')::BIGINT as cell_reviews,
        countif(observation_type='citizen_report')::BIGINT as cell_citizen,
        countif(observation_type in ('government_service','government_case'))::BIGINT as cell_government,
        countif(observation_type='nature_note')::BIGINT as cell_nature,
        countif(observation_type in ('community_note','community_caption'))::BIGINT as cell_community,
        min(record_year) as cell_first_year,max(record_year)as cell_last_year,
        min(tier)as cell_priority,
        min(ghsl_2020)as settlement_min,max(ghsl_2020)as settlement_max
        from candidates group by 1,2,3""")
    assert db.sql("select count(*)from cells where settlement_min<>settlement_max or cell_n<>cell_reviews+cell_citizen+cell_government+cell_nature+cell_community").fetchone()==(0,)
    db.sql("""create temp table sequence as with strat as(
      select cells.* exclude(settlement_min,settlement_max),
      sha256('smell-area-cells-1|'||record_id)as draw,
      row_number()over(partition by cells.country,cell_priority,source_id order by draw,record_id)as source_round
      from cells join candidates c using(record_id)
      where cells.country=c.country and cells.ghsl_col=c.ghsl_col and cells.ghsl_row=c.ghsl_row and cell_priority=tier)
     select *exclude(draw,source_round),row_number()over(partition by country order by cell_priority,source_round,draw,record_id)as cell_rank_in_area
     from strat""")
    db.sql("""create temp table markers as select u.*,s.* exclude(record_id,country),cell_rank_in_area<=100 as area_cap100
         from urban u join sequence s using(record_id,country)""")
    n,assigned,areas,markers,sub,capped,noncap,worldok,usok=db.sql("""select count(*),sum(cell_n),count(distinct country),
          count(distinct record_id),countif(is_non_us), countif(area_cap100),countif(area_cap100 and is_non_us),
          countif(cell_screened_n>0),countif(cell_screened_n>0 and is_non_us)from markers""").fetchone()
    assert n==markers==db.sql("select count(*)from cells").fetchone()[0] and areas==153 and assigned==980716
    assert db.sql("""select count(*)from markers where (cell_priority=1) is distinct from comparison_ok
          or (cell_priority=1) is distinct from (cell_screened_n>0)
          or (cell_priority=2 and(observation_type<>'nature_note'or odor_status<>'text_mention'))
          or spatial_scope <> 'coarsened_point' or ghsl_2020<21""").fetchone()==(0,)
    assert db.sql("""select count(*)from(select country,countif(area_cap100)as selected,count(*)as total
        from markers group by 1 having selected<>least(100,total))""").fetchone()==(0,)
    print('Cell counts',n,assigned,areas,capped,noncap,flush=True)

def save_csv(db,dst,sql):
    p=dst.with_suffix('.tmp')
    db.sql(f"""copy ({sql})to '{p.as_posix()}' (format csv,header true)""")
    with dst.open('wb')as d,p.open('rb')as f:
        d.write(b'\xef\xbb\xbf')
        shutil.copyfileobj(f,d)
    p.unlink()

def gis_file(db,dest):
    import pyogrio,shapely
    from pyogrio.raw import write_arrow
    file=dest/'urban_cells.gpkg'
    data=db.sql("""select record_id,country,country_zh,comparison_region,subregion,is_non_us,source_id,observation_type,city,area,
      record_year::integer as record_year,record_month::integer as record_month,date_basis,
      odor_status,odor_category,odor_subcategory,quality_flags,comparison_ok,ghsl_2020::integer as ghsl_2020,grid_degrees,
      ghsl_col,ghsl_row,cell_n,cell_sources,cell_screened_n::BIGINT AS cell_screened_n,cell_reviews::BIGINT AS cell_reviews,cell_citizen::BIGINT AS cell_citizen,cell_government::BIGINT AS cell_government,cell_nature::BIGINT AS cell_nature,cell_community::BIGINT AS cell_community,
      cell_first_year::integer as cell_first_year,cell_last_year::integer as cell_last_year,
      cell_priority,cell_rank_in_area,area_cap100,longitude,latitude from markers order by country,cell_rank_in_area""").to_arrow_table()
    x=data['longitude'].to_numpy();y=data['latitude'].to_numpy()
    geometry=shapely.points(x,y)
    assert shapely.is_valid(geometry).all()
    out=data.drop(['longitude','latitude']).append_column('geometry',pa.array(shapely.to_wkb(geometry),type=pa.binary()))
    write_arrow(out,str(file),driver='GPKG',layer='urban_cells',geometry_name='geometry',geometry_type='Point',crs='EPSG:4326',
        layer_options={'SPATIAL_INDEX':'YES','DESCRIPTION':'每个地区的每个 GHSL 2020 城镇网格只显示一条概化点记录。cell_n 表示该格对应主表记录数。area_cap100=1 限制每地至多 100 格。'})
    ref={i:(float(a),float(b),c,r,n,sel)for i,a,b,c,r,n,sel in zip(data['record_id'].to_pylist(),x,y,data['ghsl_col'].to_pylist(),
        data['ghsl_row'].to_pylist(),data['cell_n'].to_pylist(),data['area_cap100'].to_pylist())}
    verify_gis(file,ref)

def verify_gis(file,ref):
    cx=sqlite3.connect(file.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        assert cx.execute('pragma integrity_check').fetchone()==('ok',)
        assert not cx.execute('pragma foreign_key_check').fetchall()
        assert cx.execute('select table_name,geometry_type_name,srs_id from gpkg_geometry_columns').fetchall()==[('urban_cells','POINT',4326)]
        assert cx.execute("select count(*)from rtree_urban_cells_geom").fetchone()==(len(ref),)
        assert cx.execute("select count(*)from urban_cells t left join rtree_urban_cells_geom g on g.id=t.fid where g.id is null").fetchone()==(0,)
        for i,b,c,r,n,sel in cx.execute('select record_id,geom,ghsl_col,ghsl_row,cell_n,area_cap100 from urban_cells'):
            assert b[:13]==bytes.fromhex('47500001E61000000101000000') and len(b)==29
            x,y=struct.unpack_from('<dd',b,13)
            assert ref.pop(i)==(x,y,c,r,n,bool(sel))
        assert not ref
    finally:cx.close()
    print('Checked spatial index and every marker position.',flush=True)

def run(out,gis=False,compare=False):
    out=out.resolve();os.chdir(ROOT)
    if "'"in out.as_posix():raise ValueError('Use a path without an apostrophe')
    db=duckdb.connect()
    db.sql(f"""set memory_limit='380MB';set threads=1;set timezone='UTC';set preserve_insertion_order=false;set temp_directory='{out.as_posix()}/spill'""")
    prepare(db)
    full="select *from markers order by comparison_region,country,cell_rank_in_area"
    f=out/'urban_cells.parquet'
    db.sql(f"copy ({full}) to '{f.as_posix()}'(format parquet,compression zstd,compression_level 8)")
    for label,pred in [('urban_cap100','area_cap100'),('urban_cap100_non_us','area_cap100 and is_non_us')]:
        q=f"select * from markers where {pred} order by comparison_region,country,cell_rank_in_area"
        save_csv(db,out/(label+'.csv'),q)
        with (out/(label+'.csv')).open(encoding='utf-8-sig',newline='')as fx:
            records=list(csv.DictReader(fx))
        assert [r['record_id']for r in records]==[r[0]for r in db.sql("select record_id from ("+q+")").fetchall()]
        assert len(records)==len({(r['country'],r['ghsl_col'],r['ghsl_row'])for r in records})
        if label.endswith('non_us'):assert all(r['is_non_us']=='true'for r in records)
    save_csv(db,out/'urban_by_area.csv',"""select country,country_zh,comparison_region,is_non_us,
      sum(cell_n) as records,count(*) as cells,countif(area_cap100)as capped_cells,
      countif(cell_priority=1) as screened_cells,countif(cell_priority=2) as nature_mention_markers,
      countif(cell_priority=3) as other_markers,countif(area_cap100 and cell_priority=1) as capped_screened
      from markers group by all order by comparison_region,records desc,country""")
    def stats(where):
        q=db.sql("""select sum(cell_n) as records,count(*) as cells,count(distinct country) as areas,
             count(distinct(ghsl_col,ghsl_row))as unique_cells,countif(cell_priority=1)as screened_cells,
             count(distinct country)filter(cell_priority=1)as screened_areas,countif(cell_priority=2)as nature_markers,
             countif(cell_priority=3)as other_markers,countif(area_cap100)as capped_cells,
             countif(area_cap100 and cell_priority=1)as capped_screened,
             countif(area_cap100 and cell_priority=2)as capped_nature,
             countif(area_cap100 and cell_priority=3)as capped_other from markers where """+where)
        return dict(zip(q.columns,q.fetchone()))
    result=dict(grid_crs=GRID_CRS,grid_year=2020,cell_metres=1000,left_m=-18041000,top_m=9000000,zero_based=True,
                world=stats("true"),non_us=stats("is_non_us"),no_repeated_country_cell=True)
    print(result,flush=True)
    (out/'urban_checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    if gis:gis_file(db,out)
    if compare:
        for name in ['urban_cap100.csv','urban_cap100_non_us.csv','urban_by_area.csv','urban_checks.json']:
            assert (out/name).read_bytes()==(ROOT/'catalogue'/name).read_bytes(),name
        orig=ROOT/'catalogue/urban_cells.parquet'
        assert pq.read_table(orig).equals(pq.read_table(f))
        pts=db.sql('select record_id,longitude,latitude,ghsl_col,ghsl_row,cell_n,area_cap100 from markers').fetchall()
        verify_gis(ROOT/'catalogue/urban_cells.gpkg',{p[0]:tuple(p[1:])for p in pts})
        print('All six spatial catalogue files agree.')
    db.close()
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,help='New directory to keep outputs')
    ap.add_argument('--gis',action='store_true',help='Also build a fresh GeoPackage')
    a=ap.parse_args()
    if a.out:
        a.out.mkdir(exist_ok=False,parents=True)
        run(a.out,a.gis)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp),a.gis,True)
