"""Build up-to-date bilingual metadata with counts for the core and separate evidence layers."""
from coverage import *
ADDED={
'patrol_checkpoint':'实地巡查站号，见 patrols。原表无数值经纬度，未用设施或城市中心代替，亦非气味的源头坐标。',
'patrol_visit':'实地巡查日。时钟以香港当地时间解释，有分钟证据才换算为 UTC。香港净化海港计划的部分记录仅保留到日。',
'patrol_conflict':'项目等级与描述矛盾，或同站的报告汇总和附录评分相异。核查前不宜作为明确检出或未检出。',
'patrol_below_threshold':'巡查为 0 级。未闻到或弱到不能明确描述，不能等同于环境中完全没有气味。',
'patrol_detected':'巡查等级大于零。三人制要求三人均大于零，允许具体强度不同。',
'patrol_mixed_panel':'三人制巡查时有的评审为 0，有的评审大于 0。',
'patrol_reading':'按香港新界东南项目公开查询系统的巡查点与当地时钟抽取。保留 0 级。',
'patrol_panel':'香港净化海港计划报告表 3.1。每个站点日合为一行，原始三份评分列在 patrols/hk_hats.csv。',
'descriptor_missing':'巡查给出非零评分但没有气味描述，未从设施用途推断气味种类。',
'panel_disagreement':'同一个站点的三人强度评分不一致。主表统一强度留空，原始值另列。',
'appendix_disagreement':'现场附表与报告的表 3.1 记载有差异。保留两套值，统一强度留空。',
'multiple_field_entries':'该站点日有多套现场数据。主表按表 3.1 保留一条，时钟、天气留空。',
'wind_direction_invalid':'附表的风向内容不是方位标记，留空。',
'curated_coverage':'按地理缺口检索后选入的一份公开资料。只做来源索引和案例研究，不作为发生率或代表性样本。',
'reported_area':'原文明确提及的城市、社区、区域或岛屿，未给资料补坐标。',
'agency_data_cutoff':'资料所标的汇总截止日。无法按此还原现场体验日或网页发布日期。',
'account_publication':'当地新闻、访谈、机构通报或现场记录的公开日期或刊期，非体验日期。',
'historical_publication':'历史专著或回顾性访谈的出版年份。叙述的情况可能远早于出版时间。',
'recalled_period':'回忆材料所述的时段，网页发布时间不详。日期未精确到天。',
'journal_period':'行程或日志月份，仅作资料的粗粒度索引。',
'document_submitted':'项目文件注明的提交日期，现场描述的实际发生日未知。',
'documented_mention':'有公开出处的具体气味叙述。一个文献条目可能涉及多人、多处或多天，未拆分为个人上报。',
'document_review':'依据地名、原文气味语境及时间证据择取有出处的资料，中文摘要和场所编码见 published_accounts.csv。',
'checkin_month_only':'只知道入住月份，未知入住年份。不可与发布日期年份拼接。',
'conflicting_settings_withheld':'来源或感知环境存在歧义，留空一个或两个推断字段。',
'country_only':'只有国家或地区级位置，未设点。',
'cultivated_or_captive':'来源标为栽培或圈养，可能与自然生境不同。',
'handled_specimen':'措辞提示采摘、揉碎、切开或接触样本，不能视为自然空气气味。',
'information_request':'来源归类为咨询或信息请求。',
'map_note_location':'位置对应地图备注，时间对应评论。无法确认体验日期和准确闻味点。',
'month_only_source':'来源只提供月精度，没有补写日。',
'nearby_term_only':'按同一语境内邻近的气味词或对象归类，关联仍有不确定性。',
'organism_context':'生物观察中的气味线索，不代表城市环境暴露。',
'outside_urban_grid':'舍入点位未通过 GHSL 2020 城镇或近郊筛选，可能是乡村、水面或未能分类。',
'platform_stay_month':'平台提供入住年月。未细化到闻到气味的具体日期。',
'platform_visit_month':'平台提供到访年月。未细化到闻到气味的具体日期。',
'regional_market':'该租房市场跨越多个聚落或行政单元。',
'request_without_key':'缺少可用的源工单编号，以公开字段生成键。',
'separate_nuisance_clock':'另有干扰开始或结束字段，单列在 metadata/amsterdam_clocks.csv，需核对时间顺序。',
'specimen_context':'植物标本采集或描述，单列为天然气味证据。',
'split_ticket':'源记录或工单含多条分类、子项或非唯一编号。请勿直接作为独立事件频次。',
'staff_text_only':'仅在处理人员的答复中识别出气味，未把它视为投诉人陈述。',
'undated_source':'可用记录缺少可靠的日期，仅放在补充表。',
'unknown_point_accuracy':'原记录没有位置精度，公开坐标的舍入位数不代表定位准确度。',
'accommodation_country':'住宿设施所在国家或地区，非旅客国籍。无可核实城市时留空。',
'nature_nearest_populated_place':'生物观测点，地名来自附近聚居地，无行政边界保证。',
'nature_point_only':'舍入后的生物观测点，未指定城市。',
'note_nearest_populated_place':'备注位置及附近聚居地。不能等同于气味来源。',
'note_point_only':'地图备注位置，未指定聚居地。',
'review_city':'评论对应的住宿、景点或设施所在城市。无可靠点位时不地理编码。',
'review_region':'评价所涉的地区或目的地，无精确点位。',
'service_display_point':'工单系统公开显示的地理位置，可能已经处理。',
'specimen_grid':'标本点位按 0.1 度舍入。不能解释为居民报告点。',
'map_comment_posted':'地图备注中匹配评论的发布时间。',
'nature_observation_date':'经核对的生物观察日期，气味描述可能后来补写。未推断闻味时刻。',
'review_month_as_published':'来源只给评论年月，查 record_year 和 record_month。',
'review_publication_year':'只知评论发表年份。入住月另见 checkin_month。',
'specimen_collection':'标本采集日期。描述与入库可能更晚。',
'undated_review':'资料无可靠年月。保留无日期记录供词类分析。',
'followup_mention':'工作人员处理记录提到气味，无法确认居民原始投诉是否含气味。',
'odor_or_noise':'服务菜单合并气味与噪声，不能分辨投诉对象。',
'botanical_remarks':'筛选标本字段里的气味描述，剔除仅指物种名称或地名的匹配。',
'complaint_column_terms':'只检索政府公开表中的反映事项，排除仅在处理答复出现的气味。',
'local_review_context':'在公开评价研究语料中使用邻近词、排除规则及复核清单。',
'mapped_note_screen':'检索地图备注气味句并逐条筛查入选上下文。',
'organism_note_context':'筛选生物观察备注中的气味语境，保留来源与许可。',
'organism_structured':'从 iNaturalist 结构化气味字段中提取，包括明确表示无味的记录。',
'response_context_reviewed':'复核工单处理答复中的气味措辞，单列为跟进提及。'}
FIELDS={
'collection_wave':('收录批次','v1 是原版明细，world 是本次非美增补，territory_reference 为五个美国属地的文献索引。批次与记录发生时间分开。'),
'record_year':('记录年','依 date_basis 分为发布、受理、观察、行程、回忆或标本采集等。按年提供的评论只填这个时间列。'),
'record_month':('记录月','按记录口径的 1–12 月。只有年份时留空。'),
'checkin_month':('入住月份','Booking.com 原始入住月。无入住年，不与发布年组合。'),
'country_zh':('地区中文名称','以来源国家或地区代码匹配 regions.csv。'),
'comparison_region':('比较区','按 M49 划为六个有人长期居住的大区。美洲拆分为北美地区和拉丁美洲及加勒比地区。'),
'subregion':('次区域','地理分组细类，见 regions.csv。'),
'ghsl_2020':('聚落分类','GHSL 2020 年 1 千米网格，舍入后的点匹配。行政中心、无点和补充层不赋值。代码表见 ghsl_classes.csv。'),
'spatial_scope':('空间粒度','zero_coordinate 为舍入至经纬度零点的不可用坐标，coarsened_point 为概化点，area_centre 为行政中心，place_or_district 有城市或聚落，area_only 有地区标签，country_only 只有国家层级或地理未知。核对 country 及 location_basis。'),
'is_non_us':('非美范围','排除 US、AS、GU、MP、PR、UM、VI。无法判定国家或地区时留空。'),
'repeated_wording':('重复措辞','新增评论中命中了重复全文或相同局部语境的风险清单。false 仅表示不在清单中，不保证唯一体验。补充层未统一处理。'),
'comparison_ok':('基本筛选','状态、地理归属、审核结论、否定和重复等筛选，具体见 METHODS.md。不能保证气味发生或不同来源可以混合比较。补充层为 false。'),
'layer':('明细层','仅 extended_evidence.parquet 有此列。main 是主表，other_nature 是城镇网格外或不确定的生物记录，herbarium 是历史标本，undated_review 是无可靠日期的评价。')}
UPDATE={
'intensity_scale':'cmu_1_5 为 1–5，dnoses_ordinal_0_6 为七级，sentx_0_4 是站点巡查分级，hats_panel_0_4 仅保留三人一致且未发现冲突的强度。field_0_6 用于自采。量表不可直接互换。',
'native_category':'来源类别或标签。hk_hats 的 # 表示污水或尿味，@ 表示垃圾，#@ 为两者兼有。缺少符号不代表未检出。',
'native_detail':'来源细类或工单选项，hk_sentx 为表中可能来源。没有收录个人身份或原评论。',
'area':'来源的市场代号、行政区、公开地名、项目站号或文献地点。站号和地名须结合 source_id。',
'country':'来源地点或空间匹配的两位地区码，包括资料所用的 XK。未知时空缺。参照 regions.csv。',
'observation_type':'odor_patrol 为现场巡查，citizen_report 为应用上报，consumer_review 为消费评论，government_service 为工单，government_case 为案件，community_caption 为照片说明，community_note 为地图备注，nature_note 为自然观察，documented_account 为按地区缺口查找的公开报道或现场记述。specimen_annotation 为补充层的标本气味描述。',
'city':'可能为城市、片区、目的地或邻近地名。区域级市场可能跨城，不作全球标准城市标识。仅有国家时留空。',
'record_date':'见 date_basis。仅在有到日精度时填日期。按月或年发表时仅填 record_year 等字段。应用、受理、发布和采集时间要分开分析。',
'record_precision':'记录时间的最细可用粒度。无法定日的评论可按年份、年月或未知保留。',
'review_date':'只填能精确到日的评论日期。缺日时改查 record_year 和 record_month。',
'year':'来源明确的观察、事件开始、入住或访问年份。仅有受理、发表、采集年份时不推断体验年。核对 date_basis 与 quality_flags。',
'month':'与 year 同口径的月份，精度参见 time_precision。只有入住月而没有年份的 Booking.com 数据另见 checkin_month。',
'grid_degrees':'公开点位按度舍入。0.001 度在纬向约 111 米，0.01 度约 1.11 千米，0.1 度约 11.1 千米。上游偏移和行政区误差另计。',
'place_type':'场所类别，来自设施属性或数据集语境，不能据此推定排放源。'}
def dicts():
 db=conn(True,285);db.sql('set threads=1');group_views(db)
 for field in ['quality_flags','location_basis','date_basis','odor_status','extraction_rule']:
  h=loadrows(V1/'metadata'/(field+'.csv'))
  labels={r['code']:r['meaning_zh']for r in h}
  labels.update(ADDED)
  labels['review_publication']='评价发表日。入住月可能不同。'
  labels['scale_presence_disagree']='强度等级与存在性或气味文字不一致。请核对来源和其他标记。'
  results=records(db,f"""select code,countif(layer='main') as rows_in_release,countif(layer<>'main')as rows_supplemental
  from (select layer,unnest(string_split({field},'|')) as code from details)
  where code<>''group by code order by rows_in_release desc,code""")
  ctocsv(M/(field+'.csv'),[dict(code=r['code'],meaning_zh=labels[r['code']],rows_in_release=r['rows_in_release'],rows_supplemental=r['rows_supplemental']) for r in results])
  print(field,len(results),flush=True)
 t=loadrows(V1/'metadata/odor_taxonomy.csv')
 for cat,sub,name in [('absence','below_detection','巡查零级或未辨明'),('sanitation','sewage_or_urine','污水或尿味（合并标签）')]:
  t.append(dict(odor_category=cat,odor_subcategory=sub,name_zh=name))
 tax={i['odor_subcategory']:i['odor_category'] for i in t}
 cats=db.sql("select distinct odor_subcategory,odor_category from details").fetchall()
 assert not [(a,b,tax.get(a))for a,b in cats if tax.get(a)!=b],[(a,b,tax.get(a))for a,b in cats if tax.get(a)!=b]
 k=collections.Counter()
 for key,layer,name,n in db.sql("""select 'primary',layer,odor_subcategory,count(*) from details group by all
 union all select 'additional',layer,z,count(*)from (select layer,unnest(string_split(additional_odors,'|')) as z from details)group by all""").fetchall():
  assert name in tax,name
  k[key,layer=='main',name]+=n
 for r in t:
  for lab in ['primary','additional']:
   r[lab+'_rows']=k[lab,True,r['odor_subcategory']]
   r[lab+'_supplemental']=k[lab,False,r['odor_subcategory']]
 ctocsv(M/'odor_taxonomy.csv',t)
 h=loadrows(V1/'metadata/field_dictionary.csv')
 for i in h:i['interpretation_zh']=UPDATE.get(i['column'],i['interpretation_zh'])
 schema=pq.read_schema(OUT/'all_observations.parquet')
 assert schema.names[:43]==[r['column'] for r in h]
 for key in schema.names[43:]+['layer']:
  label,note=FIELDS[key]
  h.append(dict(column=key,parquet_type='string' if key=='layer' else str(schema.field(key).type),name_zh=label,interpretation_zh=note))
 ctocsv(M/'field_dictionary.csv',h)
 print('columns',len(h),'categories',len(t))
 db.close()
if __name__=='__main__':dicts()
