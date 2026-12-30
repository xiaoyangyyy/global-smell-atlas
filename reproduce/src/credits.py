"""Full data credits and original public download references. No signed redirect URLs or credentials."""
from common_world import *
from urllib.parse import urlsplit,parse_qsl

mdsets={'md1':('africa_dest','Four African countries','只取有年月的气味提及。日期到月为止，按目的地归类。'),
 'md6':('indo_hotel','Indonesia','无可核实的评论日期，仅放入补充层。'),
 'md7':('salalah_om','Salalah, Oman','只保留评论日与可核对的入住年月。年月不逆推入住日。'),
 'md10':('bantabsa','Bangladesh','孟加拉语酒店评价，筛查日期与实际到访月份。'),
 'md13':('in_attractions','India','景点评论没有可核实的日期，仅放入补充层。'),
 'brhot':('br_hotels','Brazil, hotel reviews','城市无法逐条还原，仅记录国家及原评论日期。')}
zen={'cafe':('riyadh_cafes','Riyadh, Saudi Arabia'),'saudi':('saudi_sites','Saudi Arabia'),
 'lanka':('lanka_dest','Sri Lanka'),'webis':('webis_2014','Hotel reviews outside the United States')}
BY='https://creativecommons.org/licenses/by/4.0/'
OD='https://opendatacommons.org/licenses/odbl/1-0/'
def make():
 src=loadrows(M/'version1/sources.csv')
 for i in src:
  if i['source_id']=='inside_airbnb':
   i['scope']='90 markets, 37 country or area codes'
   i['transformations_and_limits_zh']='按公开快照去重，提取结构化气味标签，坐标舍入至 0.01 度。省略原文、房源键和用户标识。市场范围、时间及文件见 inside_airbnb_attribution.csv。市场分母为去重后的非空评论。'
 def add(source,scope,layer,credit,dataset,url,license,evidence,limits,more=''):
  src.append(dict(source_id=source,scope=scope,table_group=layer,credit=credit,dataset=dataset,source_url=url,
   license_or_access=license,terms_or_evidence_url=evidence,transformations_and_limits_zh=limits,additional_documentation=more))
 link='https://huggingface.co/datasets/Booking-com/accommodation-reviews'
 add('booking_com','Publication year 2023, outside US and territories','detail','Booking.com / Reda Igebaria, Eran Fainman, Sarai Mizrachi, Moran Beladev and Fengjun Wang',
  'Booking.com Accommodation Review Dataset, train and validation, e72374fb655787f842e1479624f8e1ee00b189bd',link,
  'The data card states non-commercial use and links CC BY-SA 4.0. Treat as research only pending clarification.',link+'/blob/main/README.md',
  '英语多主题评价，按住宿地点聚合，筛去重复及空白。未收录原文、人名或房源。来源的非商业说明与所链许可存在差异。公开或商业再利用前须核实。','https://creativecommons.org/licenses/by-sa/4.0/')
 src.extend(loadrows('src/study_credits.csv'))
 for k,(key,scope) in zen.items():
  d=js(RAW/'zen'/(k+'.json'));q=d['metadata']
  assert q['license']['id']=='cc-by-4.0'
  add(key,scope,'supplement'if k in ('saudi','cafe')else'detail',' / '.join(i['name']for i in q['creators']),q['title'],'https://doi.org/'+d['doi'],
   'CC BY 4.0 (Zenodo release)',BY,('没有可核实的记录日期，单独保存。'if k in ('saudi','cafe')else'采用评论日期或来源可辨认的日期。')+' 标签来自本次词句识别。省略评论和身份信息。')
 a='https://api.data.amsterdam.nl/v1/docs/datasets/meldingen.html'
 add('amsterdam_mor','Amsterdam','detail','Gemeente Amsterdam','Meldingen over de Openbare Ruimte in Amsterdam',a,'Creative Commons Naamsvermelding',a,'提取气味相关工单，混合噪声菜单单列。干扰起止时钟见 amsterdam_clocks.csv。')
 b='https://donnees.montreal.ca/dataset/requete-311'
 add('montreal311','Montréal','detail','Ville de Montréal','Requêtes 311',b,'CC BY (source catalogue)',b,'按 odeur 查询，去重和清理跨档重叠。咨询、味道与气味混合菜单及取消工单另标。')
 add('bbmp_sahaaya','Bengaluru','detail','BBMP / Vonter contributors','BBMP Citizen Grievances','https://github.com/Vonter/bbmp-citizen-grievances','ODbL 1.0',OD,'在处理答复中筛查气味提及。仅发布片区与结构化信息，不能确定原投诉内容。数据库改编沿用 ODbL。')
 add('cn_inspection_more','Selected mainland China government case tables','detail','上海、福州、临沂、郑州、登封等属地政府公开资料','生态环境保护督察信访事项公开表摘录','china_case_sources.csv','Government disclosures, no general licence assumed','china_additional_references.csv','只提取反映内容中的异味事实字段与案件结论。无原文、姓名、街址。5 份页面为局部摘录。逐条参照附表，不能当作全市发生率。')
 for key,scope,ref in [('inat_notes','Multilingual observation notes','inaturalist_attribution.csv'),('inat_fields','Structured observation fields','inat_fields_attribution.csv')]:
  add(key,scope,'detail + supplement','iNaturalist contributors, see '+ref,'iNaturalist research sample','https://www.inaturalist.org/observations',
   'Observation-specific CC0, CC BY, CC BY-SA, CC BY-NC or CC BY-NC-SA','https://www.inaturalist.org/pages/help',
   '保留公开地理信息的气味观察，按各条许可署名。舍入后在 GHSL 城镇和近郊网格的进入主表，其余进入补充层。没有提取照片和说明原文。',ref)
 add('osm_notes','Non-US map community','detail','© OpenStreetMap contributors','OpenStreetMap notes','https://planet.openstreetmap.org/notes/','ODbL 1.0','https://www.openstreetmap.org/copyright',
  '筛查公开备注的气味语境，发布结构化编码和粗略位置。时钟是备注发布时间。数据库改编沿用 ODbL。','osm_references.csv')
 add('gbif_herbarium','Selected preserved specimens from Africa, Asia, South America','supplement','GBIF publishers, see herbarium_sources.csv',
  'GBIF occurrence search, preserved botanical specimens','https://www.gbif.org/occurrence/search','CC0, CC BY or CC BY-NC as indicated by occurrence','https://www.gbif.org/terms',
  '按采集日期、原描述中的气味、空间与分类信息筛选。位置舍入至 0.1 度。检索有上限。无全文、姓名或馆藏图像。逐条授权和数据集引文见 herbarium_attribution.csv、herbarium_sources.csv。','herbarium_search.csv')
 add('ghsl','2020 fixed grid','supporting','Schiavina M., Melchiorri M., Pesaresi M. (2023), European Commission, Joint Research Centre (JRC)',
  'GHS-SMOD R2023A, Degree of Urbanisation (stage I), 2020 epoch, 1 km, Mollweide','https://doi.org/10.2905/A0DF7A6F-49DE-46EA-9BDE-563437A6E2BA',
  'CC BY 4.0',BY,'按本版概化点提取网格类别。该分类年份固定，不能表示每条记录当年的城市边界。','https://registry.opendata.aws/ghs-smod/')
 u='https://unstats.un.org/unsd/methodology/m49/overview/'
 add('un_m49','Statistical areas','supporting','United Nations Statistics Division','Standard country or area codes for statistical use',u,'Public statistical reference',u,
 '保留 M49 统计地理分组，美洲拆为两个比较区。TW 与 XK 是源数据匹配用扩展，未额外赋予 M49 编号。代码和地名仅作统计。','regions.csv')
 add('kumasi_wash','Kumasi, Ghana','survey','Sophia Skorik, James Benjamin Tidwell, Kwabena Biritwum Nyarko, Ian Ross, Bismark Dwumfour-Asare, Scott Pippa and Lars Schöbitz',
   'cleanteamghana: Clean Team Ghana, v0.0.2','https://doi.org/10.5281/zenodo.10439886','CC BY 4.0',BY,
   '只发布按提交年月、问题和原始满意度评分聚合的频数。两道问题可能对应同一张问卷。','https://openwashdata.github.io/cleanteamghana/')
 add('maputo_wash','Maputo, Mozambique','survey','Ian Ross / LSHTM Data Compass',
 'SanQoL Mozambique 2019 public data','https://datacompass.lshtm.ac.uk/id/eprint/2442/','CC BY 3.0','https://creativecommons.org/licenses/by/3.0/',
 '按问卷关联行和 c2a 组分别聚合，未发布受访者或组编号。用同一研究的公开分析文件核对正反两列编码。','https://doi.org/10.17605/OSF.IO/CX5AV')
 add('maputo_check','Maputo, Mozambique','supporting','Ian Ross (2024), Open Science Framework','Data and code for validity of sanitation visual analogue scale','https://doi.org/10.17605/OSF.IO/CX5AV',
 'Public companion metadata and data. Statistics check only.','https://datacompass.lshtm.ac.uk/id/eprint/4351/','用于比对 obs_smellfa 与 obs_notsmellfa 的反向频数。不作为新样本。')
 add('wb_survey','Public response frequency tables in nine countries or areas','survey','Study producers, see survey_sources.csv. Distributed via the World Bank Microdata Library.',
  'Selected variable metadata, not household microdata','https://microdata.worldbank.org/','Research aggregates only. Check individual study terms.','https://microdata.worldbank.org/terms-of-use',
  '仅提取公开变量页中各答案行数。范围和来源逐题列出。未申请或转发限制访问的个体数据。分析与解释由本项目负责，不代表原作者或资助方。','survey_sources.csv')
 add('wikivoyage','Selected English travel-guide descriptions','context','Wikivoyage contributors. See context/guide_descriptions.csv',
 'English Wikivoyage articles, 2026-12-01 text dump','https://dumps.wikimedia.org/enwikivoyage/','CC BY-SA 4.0','https://en.wikivoyage.org/wiki/Wikivoyage:Copyleft',
 '目的性选取，逐条转写为场所和气味标签，未收录原文或图片。署名和历史版本链接见各行。修订时间不代表感知时间。本层沿用原许可。','https://creativecommons.org/licenses/by-sa/4.0/')
 add('lsahr_audit','Excluded corpus','audit','LSAHR dataset authors','Large-Scale Arabic Hotel Reviews dataset','https://github.com/mnskaho/LSAHR_dataset',
 'CC BY-NC 4.0','https://github.com/mnskaho/LSAHR_dataset','因相同文本在多城市反复出现，整批未纳入。lsahr_locations.csv 只用于解释审核覆盖。')
 add('published_accounts','Purposive coverage of additional geographic areas','detail','Individual outlets and institutions credited in published_accounts.csv',
 'Dated published accounts, institutional records and field notes','published_accounts.csv','Source-specific terms. Factual indexing and original short Chinese descriptions only.','published_accounts.csv',
 '每个新增地区只取一项有明确气味描述的资料。保留时间依据，原文地点不推点位，不并入同口径样本。原作者保留各自作品的权利。')
 add('un_members','UN membership coverage check','supporting','UN Dag Hammarskjöld Library','Current UN Member States',
 'https://research.un.org/en/unmembers/currentmembers','Public reference list','https://www.un.org/en/about-us/member-states',
 '按 193 个国家标题与地区码核对。The Bahamas、科特迪瓦、英国和美国使用显式名称映射。')
 from get_sa import pdfs
 for key,nm,who,title,comment in [
  ('uha','Upper Highway, eThekwini, January–May 2017','WSP for Upper Highway Air','Air Quality Impact and Odour Assessment for Shongweni Landfill, November 2017',
   '第 46–48 页。总量、印刷百分比和按图估读的比例分开保存。三张表共用同一报告期。不能展开成事件或相加。'),
  ('wcape','Western Cape, 2016–2024','Western Cape Government, Department of Environmental Affairs and Development Planning',
   'State of Air Quality Management, Western Cape 2024, figs 4-1 to 4-6','第 159–162 页。只取 offensive odours 一列。图表估读值和原文确认数分列，读图区间是像素容差。')]:
  add('za_'+key,nm,'statistics',who,title,pdfs[key],'Public report. Derived statistics and numeric chart readings. No text or figures included.',pdfs[key],comment)
 portal='https://sentx-ema.com.hk/data_search_OM.php'
 manual='https://sentx-ema.com.hk/Monthly%20EM&A/63Mar24/0465169_Monthly%20EM&A%20Report%20No.63%20Mar%2024_v1.htm'
 add('hk_sentx','Hong Kong, SENTX OP1–OP17','detail','ERM-Hong Kong Ltd., SENTX EM&A programme',
  'Odour Monitoring Data, operation phase',portal,'Public query. No open redistribution licence assumed.',manual,
  '公开表单按年分页核对，按表 2.6 区分 0–4 级。45 条缺测只留在巡查登记表。气象和可能来源保留来源的不确定性。','../patrols/hk_sentx.csv')
 add('hk_hats','Hong Kong, HATS Stage 2A, 13 selected patrol days','detail','Hong Kong Drainage Services Department, HATS 2A monitoring reports. Individual reports listed in patrols.',
   'Operational odour patrol summary table 3.1, selected field sheets in Appendix C','../patrols/hk_hats_sources.csv',
   'Factual data transcribed from public reports. Third-party and government rights reserved.','../patrols/hk_hats_sources.csv',
   '每个站点每日合为一行，三人评分逐列保留。只有一致且未发现冲突的强度进入主表。选定日期与附表的空缺见方法。','../patrols/hk_hats.csv')
 ctocsv(M/'sources.csv',src)
 print('Source rows',len(src),flush=True)
 return {r['source_id']for r in src}
def downloads(ids):
 rows=[dict(collection_wave='v1',**r)for r in loadrows(M/'version1/downloads.csv')]
 tab=loadrows(M/'survey_sources.csv')
 public_wb={f"wb/meta/{r['catalog']}.xml"for r in tab}|{f"wb/vars/{r['item_key']}.html"for r in tab}
 wash={'cleanteamghana.csv':'kumasi_wash','mz.csv':'maputo_wash','mz_check.csv':'maputo_check'}
 studies={'africa':'africa_dest','bengali':'bantabsa','brhot':'br_hotels','india':'in_attractions','indonesia':'indo_hotel','oman':'salalah_om'}
 base={'members':'un_members','inside':'inside_airbnb','nl':'amsterdam_mor','in':'bbmp_sahaaya','montreal':'montreal311','booking':'booking_com','gb':'gbif_herbarium',
 'gb_pub':'gbif_herbarium','inat':'inat_notes','inat_fields':'inat_fields','osm':'osm_notes','voy':'wikivoyage'}
 for path in sorted(RAW.rglob('*.source.json')):
  k=path.relative_to(RAW).as_posix().removesuffix('.source.json')
  root,tail=k.split('/',1)
  if root=='wb' and k not in public_wb:continue
  if root=='wash' and tail not in wash:continue
  if root=='south_africa':
   if tail not in ('uha.pdf','wcape.pdf'):continue
   key='za_'+tail.split('.')[0]
  elif root=='sent':
   if not (tail.startswith('odor_')or tail=='data_search_OM.php'):continue
   key='hk_sentx'
  elif root=='wash':key=wash[tail]
  elif root=='wb':key='wb_survey'
  elif root=='geo':key='un_m49'if 'm49' in tail else 'ghsl'if 'smod' in tail else 'georeferencing'
  elif root=='studies':
   if tail.startswith('lsahr'):continue
   key=next(v for q,v in studies.items()if tail.startswith(q))
  elif root=='zen':key=next(v[0]for q,v in zen.items()if tail.startswith(q))
  elif root in base:key=base[root]
  else:continue
  assert key in ids,key
  x=js(path);url=x['requested']
  u=urlsplit(url)
  assert u.scheme in ('http','https')and not u.username and not u.password
  assert not any(re.search('token|credential|signature|secret|password|api_key|auth|session',nm,re.I)for nm,_ in parse_qsl(u.query))
  assert re.fullmatch('[a-f0-9]{64}',x['sha256'])
  rows.append(dict(collection_wave='world',source_id=key,download_path=k,source_url=url,accessed_utc=x['accessed_utc'],bytes=x['bytes'],sha256=x['sha256'],http_last_modified=x.get('last_modified')))
 ctocsv(M/'downloads.csv',rows)
 print('Download receipts',len(rows))
if __name__=='__main__':downloads(make())
