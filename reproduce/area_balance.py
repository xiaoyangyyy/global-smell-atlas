"""Readable geographic comparison. Run at the release root with Python 3.11 or newer; no network required."""
from pathlib import Path
import csv, collections, sys, tempfile, argparse

ROOT=Path(__file__).resolve().parents[1]
def rows(p):
    with (ROOT/p).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def counts(name):
    result=collections.Counter()
    for r in rows('comparisons/limited/by_area.csv'):
        if r['sample']==name:
            assert r['country'] not in result
            result[r['country']]=int(r['selected'])
    return result
def build(dest):
    regions={x['country']:x for x in rows('metadata/regions.csv')}
    a=rows('statistics/area_evidence.csv')
    c={x['country']:x for x in rows('statistics/country_coverage.csv')}
    doc={x['country']:x for x in rows('metadata/published_accounts.csv')}
    original={x['country']:int(x['original_n']) for x in a}
    eligible={x['country']:int(x['screened_reviews']) for x in a}
    world=counts('world_area_2pct')
    exus=counts('non_us_area_2pct')
    both=counts('world_six')
    five=counts('non_us_five')
    cat=collections.Counter(r['country']for r in rows('catalogue/area_cap100.csv'))
    urban=collections.Counter({r['country']:int(r['n'])for r in rows('comparisons/by_country.csv')if r['sample']=='urban_regions_equal'})
    table=[]
    cells={r['country']:r for r in rows('catalogue/urban_by_area.csv')}
    assert len(cells)==153 and sum(int(x['records']) for x in cells.values())==980716
    assert sum(int(x['cells']) for x in cells.values())==27597 and sum(int(x['capped_cells'])for x in cells.values())==4772
    assert len(regions)==len(a)==len(c)==len(cat)==250 and len(doc)==69
    assert sum(eligible.values())==634090 and sum(original.values())==879107
    assert sum(world.values())==33755 and sum(exus.values())==30952 and sum(both.values())==19056 and sum(five.values())==15880
    assert len(world)==153 and len(exus)==152 and max(world.values())==675 and max(exus.values())==619
    assert set(eligible)==set(c)==set(regions)
    assert sum(cat.values())==8550 and sum(urban.values())==31698
    assert set(world)==set(both)=={k for k in c if eligible[k]}
    assert set(exus)==set(five)=={k for k in c if eligible[k] and int(c[k]['non_us_n'])}
    for row in a:
        k=row['country']
        n=int(row['main_n'])
        d=c[k]
        non=int(d['non_us_n'])
        inc=int(row['added_n'])
        extra=int(row['territory_references'])
        assert original[k]+inc+extra==n==int(d['main_n'])
        assert int(d['added_non_us'])==inc and int(d['territory_references'])==extra
        assert non in (0,n)
        assert (k in doc)==(row['account_only'].lower()=='true')
        assert int(row['point_n'])==int(d['points_excl_area_centres'])
        assert 0<=int(row['urban_point_n'])<=int(row['point_n'])<=n
        assert 0<=world[k]<=eligible[k]<=n and cat[k]==min(n,100)
        assert exus[k]<=eligible[k] and exus[k]<=non and both[k]<=eligible[k] and five[k]<=non
        assert int(row['other_main'])+int(row['documented_accounts'])==n
        article=doc.get(k,{})
        area_cells=cells.get(k,{})
        assert int(area_cells.get('records',0))==int(row['urban_point_n'])
        grade=('仅有公开记述' if article else '1–9 条'if n<10 else '10–99 条'if n<100 else '100–999 条'if n<1000 else '至少 1,000 条')
        rec={
            '地区代码':k,'国家或地区':row['country_zh'],'比较区':row['region_zh'],'次区域':regions[k]['subregion_zh'],
            '联合国会员国':'是' if row['un_member'].lower()=='true'else'否',
            '在非美范围':'是' if non else '否','明细覆盖':grade,
            '原版条数':original[k],'非美新增条数':inc,'美国属地新增文献':extra,'世界版条数':n,
            '世界版占比百分数':round(100*n/1125151,6),'非美版条数':non,
            '原版无资料':'是'if not original[k]else '否',
            '概化点数_排除行政中心':int(row['point_n']),'其中城镇及近郊点数':int(row['urban_point_n']),
            '城镇1千米格数':int(area_cells.get('cells',0)),'城镇每地最多100格入选数':int(area_cells.get('capped_cells',0)),
            '有基本筛选记录的城镇格数':int(area_cells.get('screened_cells',0)),
            '来源数':int(row['sources']),'最早记录年':row['min_record_year'],'最晚记录年':row['max_record_year'],
            '消费评价':int(d['review_n']),'市民上报':int(d['app_n']),'政府工单和案件':int(d['government_n']),
            '社区资料':int(d['community_n']),'城镇自然观察':int(d['urban_nature_n']),'专项巡查':int(d['patrol_n']),
            '公开记述':int(row['documented_accounts']),'各地最多100条目录':cat[k],
            '通过筛选的消费评价':eligible[k],'全球评价原始占比百分数':round(100*eligible[k]/634090,6),
            '全球2%上限样本条数':world[k],'全球2%样本占比百分数':round(100*world[k]/33755,6),
            '非美2%上限样本条数':exus[k],'全球六区双限制样本条数':both[k],'非美五区双限制样本条数':five[k],
            '全球六区城镇同源样本条数':urban[k],
            '补充层条数_不含主表':int(row['supplemental_n']),
            '单篇记述摘要':article.get('evidence_summary_zh',''),'单篇记述索引日期':article.get('account_period',''),
            '单篇日期依据':article.get('date_basis',''),'单篇记述署名':article.get('source_credit',''),'单篇记述链接':article.get('source_url','')}
        assert sum(rec[j]for j in ('消费评价','市民上报','政府工单和案件','社区资料','城镇自然观察','专项巡查','公开记述'))==n
        table.append(rec)
    assert sum(t['世界版条数']for t in table)==1125151-51
    assert sum(t['非美版条数']for t in table)==684194
    assert sum(t['非美新增条数']for t in table)==245988
    assert sum(t['补充层条数_不含主表']for t in table)==27658
    assert sum(t['原版无资料']=='是'for t in table)==160
    assert sum(t['非美新增条数']>0 and t['原版无资料']=='是'for t in table)==155
    table.sort(key=lambda x:(x['比较区'],-x['世界版条数'],x['地区代码']))
    with dest.open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.DictWriter(f,list(table[0]))
        w.writeheader()
        w.writerows(table)
    print('250 areas. 155 new non-US area codes. 5 territorial references. Totals and sample limits validated.')
if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--out',type=Path,help='New output CSV file, or compare against the existing one if omitted')
    opt=arg.parse_args()
    if opt.out:
        if opt.out.exists():raise FileExistsError(opt.out)
        build(opt.out)
    else:
        with tempfile.TemporaryDirectory()as tmp:
            dst=Path(tmp)/'area_balance.csv'
            build(dst)
            assert dst.read_bytes()==(ROOT/'statistics/area_balance.csv').read_bytes()
            print('CSV exactly matches the released file.')
