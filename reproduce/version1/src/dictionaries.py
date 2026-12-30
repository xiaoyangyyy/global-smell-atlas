"""Data dictionaries, count tables and reproducible audit summaries."""
from core import *
from ontology import TAX
from baseline import conn
import pycountry,shutil
M=OUT/'metadata'
S=OUT/'statistics'
DESCRIPTIONS="""record_id|记录键|本版唯一键，用于关联气象、设施和署名。一条记录只计一次。内容哈希键可能因上游修订或扰动点位改变，不宜用作跨版本人或店的标识。
source_id|来源键|查 sources.csv。跨来源不要直接将总量比较成气味发生率。
observation_type|记录类型|citizen_report 为个人上报，consumer_review 为住宿评论，community_caption 为社区图片说明，government_service 为工单，government_case 为投诉登记。
country|国家或地区|来源地区或按坐标匹配的 ISO 3166-1 两位代码。未解决时空缺。代码只用于空间分组。
city|城市或市场|住宿数据为市场名称，可能跨行政界线。全国快照不硬填城市。应用和照片可能取最近聚居地或美国邮政地名。参照 location_basis。
area|子区或市场键|按来源可为上报区域、州、服务区、区、邮区分组、行政区、项目区或住宿市场键。不可跨源合并为同一层级。
location_basis|位置依据|查 location_basis.csv。点可以是房源或照片主题、工单所涉地点、被扰动或舍入的上报点、行政区中心。都不能直接当作气味排放口。
latitude|纬度|WGS 84 十进制度。纬度和经度同时为空的记录只用于区域统计。
longitude|经度|WGS 84 十进制度。东经为正，西经为负。
grid_degrees|坐标舍入步长|单位为度，0.001 约为纬向 111 米，0.01 约 1.11 千米。上游偏移、行政区中心等误差仍存在。
place_type|场所类型|明确的场所属性。short_term_lodging 表示住宿评价场景，无法推知气味从何而来。
record_date|来源日期|按 date_basis 解读。含投诉受理、评论日期、上传日期、编号日期与应用的观察日期。按此字段作图请标明口径。
record_time|来源时刻|原始时钟或换算后的当地时间，HH:MM 或 HH:MM:SS。空白不代表零点。
date_basis|来源时间含义|查 date_basis.csv。评论日、投诉日、事件时间和现场观察时间不可互换。
record_precision|来源时间精度|day、minute 或 second。只表示可用字段的粒度，不保证实际钟表精度。
timezone|来源时区|可验证的 IANA 时区或 UTC。留空表示没有给出或无法确认。现场工具用带符号 UTC 偏移。
recorded_at_utc|来源时间的 UTC 值|仅在有可靠转换的情况下提供。政府工单的 UTC 是受理时刻。UTC 统计年份请先把读取会话设为 UTC。
review_date|评论平台日期|仅消费评价有值。来自原始 review date，没有体验日期时不填入体验年月。
year|观察或事发年份|CMU 观察时钟、经核的明确入住年月或澳洲登记的事件开始时间。仅有发布时间、受理时间或编号时留空。
month|观察或事发月份|1 到 12。评论中需同时说明年份与入住月份，未推断相对日期。
day|观察或事发日|1 到 31。不根据评论日期推断。原始登记时间不明则留空。
hour|观察或事发小时|0 到 23。CMU 使用地点时区，澳洲按表中未指明时区的事件时钟，不能跨时区直接比较。
time_of_day|时段|有小时的记录按 05–11 时 morning、12–17 时 afternoon、18–20 时 evening、其余 night。文本按邻近气味句的词语，冲突时留空。
time_precision|体验时间精度|second、minute、day、month、daypart_only、unknown。记录按原有证据的最细可用精度填，daypart_only 不能定位到某一日。
odor_status|气味证据类别|区别明确无味、最低评分、上报、文本提及、咨询、气味专类或混合菜单。查 odor_status.csv。
odor_category|气味大类|描述性类别，对应 odor_taxonomy.csv。词语相似不构成物质鉴定。
odor_subcategory|气味细类|主要词或菜单类型。unspecified 为未具体说明，unknown_foul 为仅能判别难闻。并列信息见 additional_odors。
additional_odors|同条其他气味|以竖线分隔的其余细类，最多四个。展开后按 record_id 去重。多个词可能描述同一种感受。
intensity|气味强度|来源原有数值或按明示文字转为序数。仅适合同一 intensity_scale 内比较。空值并非 0。
intensity_scale|强度量表|cmu_1_5 为 1–5 原评分。dnoses_ordinal_0_6 为七级标签顺序编码。field_0_6 仅适用于可选现场记录。
intensity_label|原强度标签|D-NOSES 的文字等级。没有原始等级时留空，不从评论形容词补分。
pleasantness|愉悦度|negative、neutral、positive。应用按明示标签，文本按气味邻近词判断。无法确定、互相冲突或只有投诉类别时留空。
hedonic_label|来源愉悦度标签|仅保留结构化来源的原标签，文本推断不回填该字段。
duration|持续时间|来源声明的持续时间或区间，保留原口径。没有把报告到处理完结的时长当作气味时长。
source_location|推测来源环境|indoor、outdoor 或空。指叙述中的来源环境，不是观察者所在位置。窗外等可能只是相对位置。经核对，只有相邻房源或楼下店铺线索时不标为户外。
perception_location|感知环境|indoor、outdoor 或空。仅由描述或明确工单场景判断。现场工具还允许 mixed。
native_category|来源主类别|原生气味类别、服务菜单、案件分类或房间类型。多房源记录不沿用单个房间属性。
native_detail|来源子类别|原有细类或工单选项，不包含评论正文、姓名、症状或精确住址。
verification|原始状态|来源审核、工单进度、案件核实或照片接纳状态。行政核实结论适用于整件举报，不代表气味本身得到证实。
extraction_rule|提取方法|指当前版本使用的规则分支，见 extraction_rule.csv 与复现脚本。
evidence_language|线索语言|首次命中的规则组，非全文语种识别。cs_sk、nordic、other_latin、id_ms 等是合并词组。
extraction_confidence|数值置信度|预留。没有标定概率，全部留空。
quality_flags|质量与范围标记|多个代码用竖线分隔，见 quality_flags.csv。空值只表示这些检查未触发。"""
FLAGS="""area_center|来源是行政片区中心，若可定位也不代表当事人所在位置。
cancelled_request|服务请求被取消。保留用于审核，请按目的过滤。
candidate_month_withheld|存在候选年月，但涉及跨月、他人经历、以前住宿、预订或含义不清，不作为当次入住月。
candidate_time_withheld|源事件时间的次序异常，体验时间留空。
case_wide_finding|是否属实回答针对整宗案件，可能同时包含噪声、废水等诉求。
clock_change_ambiguous|当地夏令时切换造成时间歧义或不可用，未转为 UTC。
food_item_odor|圣保罗早期工单涉及食物本身的异味或腐坏，不宜作为街区空气信号。
sheet_row_limit|该来源文件行数正好达到工作表行数上限，无法保证覆盖整个季度。
combined_menu|该工单选项也可能表示其他问题，例如烟雾、味觉或清洁。
end_before_start|登记表终止时间早于开始时间，保留原值供核查。
event_after_notification|事发时间晚于通知时间，单独标明并保留原值。
explicit_stay_month|评论明确说出入住年份与月份，语境已复核。只代表当次住宿月。
midnight_treated_as_date|疑似只有日期，午夜可能为默认值，保守降至日精度。
mixed_valence|同一文本提及不同感受，整体愉悦度留空。
multi_listing|同一评论编号被多个房源重复收录，日期与正文一致，只计一次。
multiple_cue_languages|同条文本命中多个线索语言组，可能为混合用语或同形词。
multiple_dayparts|多个时段线索冲突，未填单一时段。
setting_reviewed|原有室内外线索不一致，依据上下文复核。见 setting_decisions.csv。该批次以外的评论没有逐条复核位置关系。
outside_or_opening|叙述支持从外部或经窗、门、通风口等进入室内。不等于已确认排放源。
nearby_premises|评论者将室内气味与其他经营场所、住户或邻近空间相联系，实际释放环境可能仍在室内，因此来源环境留空。
outside_premises|在相关房间或经营场所以外也能闻到的描述。无法由此断定室内向户外排放。
daypart_withheld|相邻时段词可能描述噪声、睡眠等其他活动。复核后不将其用作气味体验时段。
multiple_settings|来源或感知位置出现多种环境，无法唯一判定的字段留空。
negation_in_description|应用或投诉描述出现否定词，推断的气味类型可能受到影响。
no_coordinates|无可用坐标。区域标签仍可用于统计。
no_specific_odor_term|找到了嗅觉词，但没有可确认的具体气味词。可能只有愉悦度判断。
possible_test|描述疑似测试记录，保留以便复核上报总量。
region_point_mismatch|上报区域与坐标所属国家冲突，去掉区域名，时区按点判断。
reported_event_start|使用投诉表中报告的事件开始时间，与接收时间分开。
scale_presence_disagree|来源对气味有无的菜单与强度标签不一致，保留两个原始信号。
selected_batches|来自特定环保督察批次的可核对行，不能推广至全年或全国。
selected_register|单项公开投诉登记册，不能推广至整州或全国。
source_unverified|上游标记为未审核。
unresolved_country|没有足够依据赋予两位国家或地区代码，保留坐标。
zone_unspecified|登记表未明确说明时区，保留原始时钟。
outside_expected_area|点在城市检查范围外，移除坐标。
outside_file_period|工单日期与文件标称季度、半年或双月不一致。
repeated_signature|多个相同上报特征，无法断定为重复，保留并区分键。
listing_spread_over_grid|重复评论关联的房源空间跨度过大，坐标留空。
repeated_source_id|同一原始编号重复，只保留一条。
utc_clock_only|没有可靠地点时区，使用 UTC 时钟，不填昼夜分期。"""
ODOR_STATUS="""reported|应用的气味报告。仍要注意测试、审核和量表冲突标记。
lowest_rating|CMU 最低评分。单独保留，不等同于明确正面气味或明确无味。
explicit_absence|来源明确的未闻到或报告无味，适合作单独的对照样本。
text_mention|评论或社区说明中出现的气味描述。不是测量值，也未必代表本人当场感知。
odor_menu|工单选项明确指向气味。分析投诉可再过滤已取消请求。
odor_inquiry|有关气味的咨询，不能确认为感知事件。
odor_text_case|登记或投诉陈述明确提到气味。行政核实、时间和地点精度因来源不同。
odor_or_fumes|工单菜单混合气味、烟气或气体。
odor_or_smoke|工单菜单混合气味与烟雾。
odor_or_taste|工单菜单混合味觉与气味。
odor_or_unclean|工单菜单混合气味与卫生问题。"""
TIME_BASIS="""app_observed|CMU 的 observed_at 时间戳，转为当地观察时间。UTC 复核使用 recorded_at_utc。
app_date_unspecified_zone|OdourCollect 原始 day 和 time，未给出可靠时区。保留来源时钟，未补入独立确认的体验年、月、日、时。
case_code_date|从受理编号解析的批次日期。并非现场观察日期，也不能保证是实际受理日。
case_notified|澳大利亚登记册通知时间。事发时间在年、月、日、时字段及 nsw_notification_times.csv。
review_publication|Inside Airbnb 评价日期。入住月份可能不同。
service_created|政府服务请求创建时间，可能晚于事发时间。
post_submission|Geograph 提交时刻，无可核实的统一时区。拍摄日期另存于署名表。
field_observed|离线表单填写的观察时间，不属于本版已采集样本。"""
LOCATION="""offset_point_reported_postal_place|应用已扰动的上报点，城市取附近的美国邮政地名。邮编在空间容差内时使用。
offset_point_nearest_populated_place|应用已扰动的上报点和最近的同国聚居地，非严格行政区。
offset_point_point_only|应用已扰动的上报点，缺少可靠的城市匹配。
app_point_nearest_populated_place|应用点及同国邻近聚居地名称。
app_point_point_only|应用点，无可靠城市匹配。
listing_point_and_market|房源公布位置舍入到 0.01 度，城市按来源市场名。位置并非气味来源。
listing_cluster_midpoint_and_market|一条评论关联多个近邻房源，取坐标范围中点后舍入到 0.01 度。
market_only|仅能确认属于某市场。
service_site|政府工单指向的地点。可能缺坐标，可能为设施、投诉对象或服务位置。
ward_or_city|按选区或城市归属。没有构造中心点。
district_or_city|按辖区或城市归属。没有构造中心点。
neighbourhood_center|来源给出的片区代表坐标，部分缺失。不得按事发点理解。
case_administrative_area|案件行政区范围，无坐标。
photo_subject_nearest_populated_place|照片主题点，并按同国最近聚居地标名。不是相机或气味源位置。
photo_subject_point_only|照片主题点，无可靠聚居地匹配。"""
RULES="""service_menu|固定类目筛选。混合选项另作标记。
native_menu|按结构化气味大类与小类转换为统一词表。
app_scale|只有应用评分或没有可用气味描述。
app_description_lexicon|从应用的气味描述中提取关键词。并非化学鉴定。
notification_detail_cue|澳洲登记册 EVENTDETAILS 含明确嗅觉词，从邻近描述提取关键词。
complaint_column_curated|只阅读中国大陆抽样批次的交办问题栏，逐条甄别明显气味描述，核实列单独保存。
review_affirmative_cue|多语种线索和否定、转述、歧义、语境规则。时间和地点线索另判。
caption_context_reviewed|社区照片说明先经线索筛选，再由模型复核语境，排除非气味用法和明显同次重复。"""
def kv(txt):
 return dict(s.split('|',1)for s in txt.strip().splitlines())
def dictionaries(db):
 labels=[s.split('|') for s in DESCRIPTIONS.splitlines()]
 assert [f[0]for f in labels]==F
 ctocsv(M/'field_dictionary.csv',[dict(column=x,parquet_type=str(SCHEMA.field(x).type),name_zh=l,interpretation_zh=t)for x,l,t in labels])
 for name,table in [('quality_flags',FLAGS),('date_basis',TIME_BASIS),('location_basis',LOCATION),('odor_status',ODOR_STATUS),('extraction_rule',RULES)]:
  code=kv(table)
  field="unnest(string_split(quality_flags,'|'))" if name=='quality_flags' else name
  observed=dict(db.sql(f"select v,count(*) from (select {field} v from observations) group by v").fetchall())
  assert set(observed)<=set(code),(name,set(observed)-set(code))
  ctocsv(M/(name+'.csv'),[dict(code=k,meaning_zh=v,rows_in_release=observed.get(k,0))for k,v in code.items()])
 total=dict(db.sql('select odor_subcategory,count(*) from observations group by 1').fetchall())
 extra=dict(db.sql("select sub,count(*) from (select unnest(string_split(additional_odors,'|')) sub from observations) group by sub").fetchall())
 assert (set(total)|set(extra))<=set(TAX)
 ctocsv(M/'odor_taxonomy.csv',[dict(odor_category=c,odor_subcategory=s,name_zh=z,primary_rows=total.get(s,0),additional_rows=extra.get(s,0))for s,(c,z)in sorted(TAX.items(),key=lambda e:(e[1][0],e[0]))])
def write_query(db,name,q):
 res=db.sql(q)
 ctocsv(S/name,(dict(zip(res.columns,v)) for v in res.fetchall()),res.columns)
def stats(db):
 base="""count(*) as records, count(latitude) as mapped_records,
 countif(odor_status='reported') as app_odor_reports, countif(odor_status in ('explicit_absence','lowest_rating')) as app_reference,
 countif(odor_status='text_mention' and source_id='inside_airbnb') as review_mentions,
 countif(odor_status='text_mention' and source_id='geograph') as caption_mentions,
 countif(odor_status in ('odor_menu','odor_text_case')) as specific_government_records,
 countif(odor_status like 'odor_or_%' or odor_status='odor_inquiry') as mixed_or_inquiry,
 count(year) as dated_experience_or_event, count(hour) as events_with_hour,count(intensity) as scored,
 min(record_date) as first_record,max(record_date) as last_record"""
 write_query(db,'sources_summary.csv',f'select source_id,observation_type,date_basis,count(distinct country) as country_codes,{base} from observations group by all order by records desc')
 write_query(db,'country_by_source.csv',f'select country,source_id,{base} from observations group by all order by country,source_id')
 names=[]
 overall=db.sql('select count(*) from observations').fetchone()[0]
 for v in db.sql('select country,count(*) as n from observations group by all order by n desc').fetchall():
  k,n=v
  if not k:label='Unresolved'
  else:
   iso=pycountry.countries.get(alpha_2=k)
   assert iso,k
   label={'TW':'Taiwan','HK':'Hong Kong','MO':'Macao'}.get(k,iso.name)
  names.append(dict(country=k,country_or_area=label,records=n,record_share_pct=round(n*100/overall,5)))
 ctocsv(S/'country_coverage.csv',names)
 write_query(db,'source_years.csv',f'select source_id,date_basis,year(record_date) as record_year,{base} from observations group by all order by 1,3')
 write_query(db,'odor_counts.csv','select source_id,odor_status,odor_category,odor_subcategory,count(*) as records from observations group by all order by 1,2,5 desc')
 write_query(db,'status_counts.csv','select source_id,odor_status,count(*) as records,count(latitude) as geolocated,count(year) as dated_experience_or_event from observations group by all order by 1,2')
 write_query(db,'service_menus.csv',"""select source_id,city,native_category,native_detail,odor_status,odor_subcategory,count(*) as records,
 countif(coalesce(quality_flags,'') like '%cancelled_request%') as marked_cancelled from observations where observation_type='government_service'
 group by all order by 1,2,3,4""")
 write_query(db,'citizen_months.csv',"""select source_id,date_basis,country,area,strftime(record_date,'%Y-%m') as record_month,intensity_scale,count(*) as all_reports,
 countif(odor_status='reported') as reports_with_odor,countif(odor_status='explicit_absence') as no_odor,
 countif(odor_status='lowest_rating') as lowest_rating,round(avg(intensity),3) as mean_all_scores
 from observations where source_id in ('cmu','dnoses') group by all order by 1,3,4,5""")
 write_query(db,'text_coverage.csv',"""select source_id,evidence_language,count(*) as records,count(year) as explicit_month,
 count(time_of_day) as single_daypart,count(source_location) as source_setting,
 count(perception_location) as perception_setting,count(pleasantness) as mood,
 countif(odor_subcategory not in ('unknown_foul','unspecified')) as specific_odor_term
 from observations where observation_type in ('consumer_review','community_caption') group by all order by 1,3 desc""")
def run():
 M.mkdir(exist_ok=True,parents=True);S.mkdir(exist_ok=True,parents=True)
 db=conn();dictionaries(db);stats(db)
 print('Counts',db.sql('select count(*),count(distinct country),count(latitude),count(year),count(hour) from observations').fetchone())
 db.close()
if __name__=='__main__':run()
