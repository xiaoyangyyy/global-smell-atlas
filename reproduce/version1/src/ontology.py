"""Shared bilingual taxonomy. An odor cue is required separately for reviews.
The descriptive term is not evidence of chemical composition or of a causal source."""
import re,collections
TAX={}
patterns={}
def lex(cat,sub,zh,pattern=''):
 TAX[sub]=(cat,zh)
 if pattern:patterns[sub]=pattern
lex('absence','no_odor','明确无气味')
lex('unspecified','unspecified','未具体说明')
lex('unspecified','unknown_sweet','来源未知的甜味',r'\bsweet(?:ish)?\b|甜味')
lex('unspecified','unknown_foul','笼统的难闻气味')
lex('water_waste','sewage_drain','污水与下水道',r'\b(?:(?:αποχέτευ\w*|αποχετευ\w*|канализац\w*|сток\w*|kanalizac\w*|kanalizasy\w*|gider(?:ler)?(?:den|inde|lerden)?|lağım|ściek\w*|odpadu|saluran|pembuangan|cống|kloakk\w*|avlopp\w*|afløb\w*|riool\w*|kloak\w*|ביוב|(?:ال)?(?:صرف|مجاري|مجارى))|sew(?:er(?:s|age)?|age)|septic|cesspool|plumb(?:ing)?|drains?|waste\s?water|outfall|egouts?|égouts?|égout|égouttement|canalisations?|alcantarill\w*|cloacas?|desag[üu]e\w*|esgoto\w*|ralo|fogn[ae]\w*|abfluss\w*|abflüss\w*|abwasser|kanalisation|riool\w*|afvoer|kloak\w*|kanalizasyon|kanalizacji|канализаци\w*)\b|下水|排水|污水|汙水|水沟|水溝|地漏|廢水|废水|하수|배수구|下水道|ท่อระบายน้ำ|น้ำเสีย')
lex('water_waste','sludge_leachate','污泥与渗滤液',r'\b(?:sludge|leachate)\b|污泥')
lex('sanitation','urine','尿液',r'\b(?:urine?|piss\w*|pee|ammoniacal|or[ií]n(?:a|es)?|xixi|mijo|urina|urin|pipi)\b|尿|소변')
lex('sanitation','fecal','排泄物',r'\b(?:fecal|faeces|feces|f[eé]cal\w*|poop|poo|shit|turds?|excrement\w*|kaka|merde|mierda|fezes|caca|cacca|kot)\b|粪|糞|大便|屎味|うんち|똥')
lex('sanitation','toilet_bathroom','浴室或厕所异味',r'\b(?:(?:tuvalet\w*|banyo\w*|kanalisatie|τουαλέτ\w*|μπάνι\w*|туалет\w*|ванной|ванная|wanien\w*|łazien\w*|toalet\w*|kamar mandi|vệ sinh|(?:ال)?(?:حمام\w*|دورة المياه)|(?:ה)?שירותים|badrum\w*|badeværelse\w*|badet|gemeinschaftsbad)|toilets?|bathrooms?|restrooms?|lavator(?:y|ies)|wc|banheiros?|baños?|toilettes?|salle de bain\w*|badezimmer|bagno|bagni|klo|badkamer|туалет\w*)\b|马桶|馬桶|廁所|厕所|衛生間|卫生间|洗手间|洗手間|浴室|トイレ|화장실|ห้องน้ำ')
lex('sulfur','sulfur_rotten_egg','硫味或臭鸡蛋',r'\b(?:sul(?:ph|f)(?:ur|er)\w*|rotten[- ]?eggs?|bad eggs?|hydrogen sulfide|h2s|soufre|azufre|enxofre|schwefel|uova marce|œuf pourri|huevo(?:s)? podrido\w*)\b|硫|臭鸡蛋|臭雞蛋|臭蛋味|유황')
lex('waste','refuse','垃圾废物',r'\b(?:(?:çöp\w*|śmieci\w*|мусор\w*|σκουπίδι\w*|sampah|rác|(?:ال)?قمامة)|garbage|dumpsters?|trash|rubbish|landfill\w*|waste (?:truck|bin|plant)|refuse bins?|basuras?|poubelles?|ordures?|déchets?|lixo|im[m]?ondizia|rifiuti|müll\w*|afval|мусор\w*)\b|垃圾|ゴミ|ごみ|쓰레기|ขยะ')
lex('waste','decay','腐烂与腐败',r'\b(?:rot(?:ten|ting)?|deca(?:y|ying)|decompos\w*|putrid|rancid|pudri\w*|podrid\w*|pourri\w*|podre|marcio|verfault\w*|verrott\w*|verrot\w*)\b|腐烂|腐爛|腐敗|腐败|腐臭|썩은')
lex('animal','carrion','动物尸体',r'\b(?:dead (?:animals?|fish|mice|rats?|mouse|skunk|birds?)|carrion|carcass)\b|死老鼠|死鼠|尸臭|屍臭')
lex('animal','manure_farm','农场与粪肥',r'\b(?:manure|slurry|fertili[sz]er\w*|cow dung|pig farms?|animal feed|livestock|barnyard|esti[eé]rcol|fumier|gülle|miststall|bosta)\b|糞肥|粪肥|飼料|农场|농장')
lex('animal','animal','动物',r'\b(?:(?:kedi(?:ler|nin)?|кошк\w*|собак\w*|кота|σκύλ\w*|γάτ\w*|kucing|anjing|kissan|(?:ال)?قطط|(?:ال)?كلاب)|cats?|dogs?|animals?|pets?|pigeons?|skunks?|wet dog|cows?|pigs?|rats?|mice|horses?|perros?|gatos?|animaux|chien\w*|chat\b|hunde?|katzen?|cane|cani|cachorro)\b|貓|猫|犬|狗|動物|动物|ペット|고양이|강아지')
lex('damp','mould_musty','霉味与霉菌',r'\b(?:(?:mögel\w*|muggen|mugglukt|плес\w*|затхл\w*|stęch\w*|dohos|mucegai\w*|muffa\w*|plís\w*|μούχλ\w*|μουχλ\w*|טחב|עובש|(?:ال)?عفن|jamur|apek|mốc|moisissure\w*|затхлост\w*)|mus?ty|mustiness|mildew\w*|m[ou]u?ld\w*|moisi\w*|muffa|muffig\w*|muffe|moho|bolor|mofo|schimmel\w*|modrig\w*|muf|muffy|mouldiness|grzyb\w*|pleś\w*|плесен\w*|затх\w*|mofad\w*|küf\w*)\b|霉|黴|カビ|かび臭|곰팡|퀴퀴|อับชื้น|ẩm mốc')
lex('damp','damp_stale','潮湿与闷味',r'\b(?:(?:rutubet\w*|nemli|влажн\w*|сырост\w*|vlage|υγρασ\w*|wilgo\w*|humidit\w*|chiuso|chiusa|ẩm|lembab|fukt\w*|(?:ال)?رطوب[ةه]|feuchtig\w*|kellergeruch)|damp\w*|humid\w*|humedad|stale|stagnant|wet (?:cloth\w*|carpet\w*|towels?)|feucht\w*|umid\w*|vocht\w*|сырост\w*|renfermé|abgestanden\w*)\b|潮濕|潮湿|꿉꿉|눅눅|쿰쿰|潮味|湿气|濕氣|湿気|生乾き|湿っ|습기|눅눅|อับ')
lex('smoke','cannabis','大麻烟味',r'\b(?:cannabis|weed|marijuana|marihuana|ganja|pot smoke|hashish|spliff\w*|mari(h|j)uana|maconha|drogue\w*|joint smoke)\b|大麻')
lex('smoke','tobacco','香烟与烟草',r'\b(?:(?:τσιγάρ\w*|τσιγαρ\w*|καπνο[ύυ]|сигар\w*|курев\w*|курен\w*|табач\w*|sigara\w*|papieros\w*|tytoni\w*|rokok|thuốc lá|cigarret\w*|fumo de cigarro|(?:ה)?סיגרי\w*|(?:ال)?(?:سجائ\w*|سجاير\w*|تدخين|دخان)|rauchgeruch|zigaretten\w*|röklukt|røyklukt|røglugt|rookgeur)|cig(?:s|arets?|ars?|ar+ett?es?|ar+ett?os?)?|smokers?|smoking|tobacco|tabacco|tabaco|cigarrillo\w*|cigarro\w*|zigarette\w*|tabak|tabag\w*|tabac|sigarett\w*|rokers?|roken|nikotin|nicotine|sigara|сигарет\w*|табак\w*)\b|(?<!油)(?<!柴)(?<!浓)(?<!濃)(?<!炊)(?<!硝)烟味|(?<!油)(?<!柴)(?<!浓)(?<!濃)(?<!炊)(?<!硝)煙味|香煙|香烟|抽煙|抽烟|菸|タバコ|たばこ|煙草|담배|บุหรี่')
lex('smoke','wood_fire','木柴与壁炉烟',r'\b(?:wood(?:en)?[- ]?(?:smoke|burn\w*|fire\w*|stoves?)|burn(?:t|ing) wood|woodsmoke|campfires?|charcoal|fireplaces?|bonfires?|chimne(?:y|ys)|leña|cheminée|fogueira|lenha|kamin\w*)\b|柴火|薪ストーブ')
lex('smoke','smoke_burning','烟雾与燃烧',r'\b(?:(?:duman\w*|дыма|дымом|dymu|dymem|καπνού|asap|khói|rök|røyk|røg)|smok(?:e|y|ey)|fires?|ashtrays?|burn(?:t|ing|ed)|humo|rauch\w*|qualm|fumo|fumaça|fumée|brûlé|fuego|quemad\w*|rooklucht|дым\w*|duman)\b|焦味|燒焦|烧焦|烟雾|煙霧|燻|煤煙|연기|ไหม้')
lex('cooking','barbecue_smoke','烧烤',r'\b(?:barbecu\w*|barbequ\w*|bbq|bar-b-que|grilling|grills?|asado|churrasco|parrilla|grillade\w*|kebab)\b|燒烤|烧烤|烤肉|焼肉|バーベキュー|고기 굽')
lex('cooking','fried_food','油烟与煎炸',r'\b(?:grease|greasy|cooking oil|fry(?:ing)?|fried|friture|fritura\w*|frito\w*|frittura|fettgeruch|fett|fried food)\b|油烟|油煙|炸物|油臭|기름 냄새')
lex('food','coffee','咖啡',r'\b(?:(?:кофе|kaw[ayę]|kahve\w*|καφέ|قهوة|קפה|kopi|cà phê|kaffe|kaffee\w*)|coffees?|café|kaffee|caff[eè]|koffie|espresso|cafeteria)\b|咖啡|コーヒー|커피')
lex('food','bakery','烘焙与面包',r'\b(?:bakery|bakeries|bread|baked goods|croissants?|baking|cookies?|biscuits?|pastries|boulangerie|panader[ií]a|panetteria|bäckerei|padaria|pão|bakkerij)\b|烘焙|面包|麵包|パン屋|빵')
lex('food','fish_seafood','鱼腥与海鲜',r'\b(?:fish(?:y)?|seafood|pescado|poisson|pesce|peixe|fisch\w*|vislucht)\b|魚腥|鱼腥|腥味|海鮮|海鲜|生臭|비린')
lex('food','beer_fermentation','啤酒与发酵',r'\b(?:brewer(?:y|ies)|ferment\w*|malt|hops|beer|yeast|birra|brasserie|cerveza|brauerei)\b|酒糟|啤酒|发酵|發酵')
lex('food','spices','香料与咖喱',r'\b(?:spices?|cloves?|curr(?:y|ies)|spicy|garlic|onion\w*|épice\w*|especias?|knoblauch)\b|咖喱|咖哩|卡里味|大蒜|カレー')
lex('cooking','food_preparation','餐饮与烹饪',r'\b(?:(?:yemek\w*|mutfa[ğk]\w*|фастфуд\w*|кухн\w*|едой|еды|cibo|kuchni|jedzeni\w*|φαγητ\w*|makanan|masakan|thức ăn|(?:ال)?طبخ|(?:ال)?مطعم|matlukt|madlugt|essensgeruch|küchengeruch)|kitchens?|cook(?:ing|ed|s)?|food|restaurants?|diner|pizza|meat|bacon|breakfast|cocina\w*|comida|cuisine\w*|nourriture|restaurante\w*|ristorante|cozinha|cibo|cucin\w*|essen|küche|koch\w*|keuken|koken|еда|еды)\b|食物|厨房|廚房|餐厅|餐馆|餐廳|飯菜|飯店油|飯香|美食|料理|음식|요리|อาหาร')
lex('nature','earth_rain','泥土与雨水',r'\b(?:soil|petrichor|wet (?:earth|pavement|dirt)|after rain|earthy|tierra mojada|terre mouillée)\b|泥土|土腥|雨后|雨後')
lex('nature','flower','花香',r'\b(?:flowers?|floral|roses?|jasmine|lavender|blossoms?|gardenia|honeysuckle|lilacs?|frangipani|flores|fleurs?|fiori|blumen\w*|bloemen|jasmin)\b|桂花|花香|香花|花の|꽃향|ดอกไม้')
lex('nature','vegetation','植被与木材',r'\b(?:trees?|forest|pine(?:s)?|wood(?:en)?|cedar|grass|leaves|eucalyptus|hay|vegetation|woods|herbs?|rosemary|mint|nature|madera|madeira|bosque|bois|holz\w*|legno|natuur|wald)\b|草香|青草|森林|木頭|木头|木香|木の|나무')
lex('nature','ocean','海洋气味',r'\b(?:ocean|sea|marine|seaside|salt water|seaweed|salty air|sea air|mar|mer|mare|meer|zeelucht|plage)\b|海風|海风|海水|海味|海の|바다')
lex('transport','traffic_exhaust','汽车尾气',r'\b(?:traffic|exhaust|vehicle\w*|tailpipe\w*|idling|truck fumes|échappement|escape de carro|abgase\w*)\b|尾气|尾氣|废气|廢氣|排気ガス|매연')
lex('fuel','oil_petroleum','燃油与石油',r'\b(?:petrol\w*|diesel|gasoline|kerosene|fuel|refinery|crude oil|oil and gas|oily|benzin\w*|gasolina|gasoil)\b|汽油|柴油|燃油|机油|石油|ガソリン')
lex('fuel','gas','燃气',r'\b(?:gas|propane|methane|biogas|gaz|gás|gpl|mercaptan|газ\w*)\b|瓦斯|燃气|燃氣|煤气|煤氣|ガス|가스')
lex('industrial','asphalt_rubber','沥青与橡胶',r'\b(?:rubber|tar|asphalt|bitumen|tires?|tyres?|jet fuel)\b|沥青|瀝青|橡胶|橡膠')
lex('industrial','coal_coke','煤与焦化',r'\b(?:coal|coke (?:works|plant|oven)|coking)\b|焦化|煤炭')
lex('industrial','factory','工业与工厂',r'\b(?:industry|industrial|mill|factories|factory|steelworks|pulp|power plant|metallic|metal|iron|foundry|mills?)\b|工厂|工廠|工業|工业|工場|金属|金屬')
lex('chemical','fresh_paint','油漆与装修',r'\b(?:paints?|painted|solvent\w*|varnish\w*|adhesives?|formaldehyde|glue|resin|thinner|pintura\w*|peinture|farbe|vernice|tinta)\b|油漆|装修|裝修|甲醛|漆味|ペンキ')
lex('chemical','ammonia','氨味',r'\b(?:ammonia\w*|amines?|ammoniak)\b|氨味|氨气|氨氣|アンモニア')
lex('chemical','chlorine_bleach','氯与漂白剂',r'\b(?:(?:хлор\w*|çamaşır suyu|χλωρίν\w*|chloru|clor\w*)|bleach\w*|chlorine|chloride|cloro|chlore|javel|lejía|chlor)\b|漂白|消毒水|氯气|氯氣|塩素|락스')
lex('chemical','cleaning_agent','清洁剂',r'\b(?:disinfect\w*|detergents?|clean(?:ing|er) (?:product|fluid|chemical|solution|agent|supply|supplies)s?|cleanser\w*|fabric softener|soaps?|saniti[sz]er|lysol|mothballs?|détergent\w*|lessive|désinfect\w*|productos de limpieza|waschmittel|reinigungsmittel|ammorbidente)\b|洗衣液|洗衣粉|清洁剂|清潔劑|清潔用品|樟脑|樟腦|消毒|洗剤|세제')
lex('chemical','dry_cleaning','干洗')
lex('chemical','salon','美甲店')
lex('chemical','other_chemical','其他化学气味',r'\b(?:chemical\w*|plastic\w*|fumes?|pesticide\w*|insecticide\w*|acetone|chemicaliën|chemisch\w*|chimiqu\w*|qu[ií]mic\w*|plastique)\b|化学|化學|塑料|塑膠|化学薬品|화학')
lex('fragrance','scent_product','香水与人工香氛',r'\b(?:perfume\w*|cologne|scented|air freshener\w*|fragrance(?! of)\w*|incense|diffuser\w*|parfum(?! de| du| des)\w*|profumatore|ambientador\w*|d[eé]sodorisant|duftspray)\b|香水|香熏|香薰|香氛|芳香剂|芳香劑|空气清新剂|お香|향수|방향제')
lex('human','body_sweat','汗味与体味',r'\b(?:(?:ter kokusu|пота|potu|ιδρώτ\w*)|sweat\w*|body odou?r|body odou?rs|socks?|feet|foot odou?r|transpiration|sueur|sudor|suor|schwei(?:ß|ss)\w*)\b|汗臭|汗味|体味|體味|脚臭|腳臭|땀')
lex('household','textile','床品或织物气味',r'\b(?:(?:чистое белье|бель[яеё]\w*|полотен\w*|постел\w*|pościel\w*|ręcznik\w*|ręcznik\w*|havlu\w*|çarşaf\w*|nevresim\w*|στρωμα\w*|σεντόνι\w*|πετσέτ\w*|karpet|bantal|kasur|sprei|handuk)|linen\w*|sheets?|pillow\w*|bedding|towels?|mattress\w*|blankets?|ropa de cama|couvre-lit|couvertures?|draps de lit|housses?|linge de lit|duvets?|carpets?|draps?|serviettes?|sábanas|toallas?|toalhas?|lençóis|handtücher|bettwäsche|teppich\w*)\b|枕头|枕頭|床单|床單|被褥|毛巾|地毯|布団|タオル|수건|이불|침구|布团|ふとん|枕元')
lex('water','drinking_water','饮用水')
lex('household','new_book','新书与纸张',r'\b(?:new books?|fresh paper)\b|书香|書香')
lex('industrial','biofilter','生物过滤设施')
lex('food','food_other','其他食物',r'\b(?:chocolate|caramel|hot cocoa|apples?|peach(?:es)?|pineapple|fruit\w*|fruit juice|vanilla)\b|巧克力|桃子|菠萝|鳳梨')
lex('nature','nature_other','其他自然气味')
lex('unspecified','other','其他气味')
lex('household','dust','灰尘与积尘',r'\b(?:dust|dusty|polvo|poeira|poussière|staub\w*|polvere|stoflucht|пыл\w*|kurz\w*|toz|σκόνη)\b|灰尘|灰塵|ほこり|ホコリ|먼지')
lex('household','air_conditioning','空调或通风设备',r'\b(?:air[- ]?(?:conditioning|con|conditioners?)|aire acondicionado|ar condicionado|climatisation|klimaanlage\w*|aria condizionata|кондиционер\w*|klima|(?:ال)?مكيف)\b|空调|空調|冷氣|冷气|エアコン|에어컨')
# Earliest matching description within the same short clause, with generic carriers ranked last.
def compile_patterns():
 lat=[];nonlat=[]
 for k,pat in patterns.items():
  west,sep,other=pat.rpartition(r'\b|')
  if not sep:west=pat
  if sep:
   west+=r'\b';nonlat.append('(?P<'+k+'>'+other+')')
  if not west.startswith(r'\b'):
   nonlat.append('(?P<'+k+'>'+west+')')
  else:lat.append('(?P<'+k+'>'+west[2:]+')')
 return re.compile(r'\b(?:'+'|'.join(lat)+r')'),re.compile('|'.join(nonlat))
WEST,EAST=compile_patterns()
def term_iter(s):
 yield from WEST.finditer(s)
 if not s.isascii() and re.search('[\u0e00-\u0eff\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]',s):
  yield from EAST.finditer(s)

WEAK={'textile','air_conditioning','toilet_bathroom','unknown_sweet'}
def find_terms(s,start=None,end=None):
 if not s:return []
 matches={}
 for m in term_iter(s):
  v=m.lastgroup
  d=0 if start is None else max(0,start-m.end(),m.start()-end)
  if start is not None and d>42:continue
  extra=(60 if v in WEAK else 6 if v in {'damp_stale','food_preparation','other_chemical','smoke_burning'} else 0)
  order=(d+extra,m.start())
  if v not in matches or matches[v]>order:matches[v]=order
 return sorted(matches,key=matches.get)
def put(r,values,unknown='unspecified'):
 values=list(dict.fromkeys(values))[:5]
 sub=values[0] if values else unknown
 r['odor_subcategory']=sub;r['odor_category']=TAX[sub][0]
 if len(values)>1:r['additional_odors']='|'.join(values[1:])
 return r

