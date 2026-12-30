"""Conservative multilingual extraction. One record per distinct review/post.
No direct quotes, reviewer identifiers, names, or accommodation IDs are exported."""
from core import *
from ontology import put,find_terms,TAX
from functools import lru_cache
import html
# A cue describes perceived smell. Language of matched cue only, not a language ID for the whole post.
CUES={
'en':r'\b(?:smell(?:s|y|ier|iest|ing|ed)?|smelt|odou?rs?|odou?rous|malodou?r(?:ous)?|stench|stink(?:s|ing|y)?|stank|stunk|reek(?:ing|s|ed)?|musty|mustiness|whiff of|scent(?:s)? of|aroma(?:s)? of|fragrance of|fragrant (?:air|flowers?|room|garden))\b',
'es':r'\b(?:olor(?:es|cito)?|ol[ií]a(?:n)?|olió|oler|huele(?:n)?|huelo|apest(?:a|an|aba|aban|oso|osa)|hedor|tufo|aroma a|fragancia de|maloliente)\b',
'pt':r'\b(?:cheiro(?:s|so|sa|sos|sas|sinho|sinha)?|cheira(?:va|vam|m)?|cheirou|fedor\w*|fedid[oa]s?|mau cheiro|aroma de)\b',
'fr':r'\b(?:odeurs?|mauvaises? odeurs?|sentait (?:bon|mauvais|fort|très|le |la |les |l\')|sentent (?:bon|mauvais)|[çc]a pu(?:e|ait)|puanteur|senteurs? de|parfum (?:de |des |du )|relents? (?:de|d\'))\b',
'de':r'\b(?:(?:[a-zäöüß]{0,12})ger(?:uch|üche|ueche)(?:s|en)?|riech(?:t|en|end\w*)|roch(?:en)?|gestank|stank|stinkt|duft(?:et|ete|ende\w*)?|muffig\w*|müffel\w*|modrig\w*)\b',
'nl':r'\b(?:(?:riool|rook|muf|vocht|put|afvoer|kook|lucht|sigaretten|vieze|zweet|schimmel|wc|eten|gas|bloemen|fris|vis|etens|honden|urine|tabak|chloor|hinderlijke|kelder|putjes|koffie|wasmiddel|douche)?geur(?:en|tje)?|ruikt(?:e|en)?|rook naar|stonk(?:en)?|stank|stinkt|muffe (?:lucht|kamer)|rioollucht)\b',
'it':r'\b(?:odor[ei]|puzz(?:a|ava|ano|olente|olenti)|profum(?:o|ata|ato|avano|ava|ati|ate)|maleodorant[ei]|tanfo|olezzo)\b',
'tr':r'\b(?:koku(?:su|ları|yordu|ydu|dan|lar|nun|sunu|sundan|yor|ya)?|kokuyordu|kokuyor|koktu|kokan|kokusu\w*)\b',
'ru':r'\b(?:запах\w*|пахл[аои]?|пахн\w*|воня\w*|затхл\w*|аромат\w*|вонюч\w*)\b',
'pl':r'\b(?:zapach\w*|smród|śmierd\w*|pachni\w*)\b',
'cs_sk':r'\b(?:zápach\w*|smrad\w*|vůně|vôňa)\b',
'nordic':r'\b(?:(?:røyk|rök|røg|mat|mögel|mugg|kloak|kloakk|avlopp|kælder|tobak|dårlig|fukt|mögel|svett|röklukt|afløbs|mad|fugt|källar|tobaks|cigarett|kloakk|muggen|röknings|urin|mug)?lukt(?:en|er|ar|ade|a)?|(?:røyk|rök|røg|mat|mögel|mugg|kloak|kloakk|avlopp|kælder|tobak|dårlig|fukt|mögel|svett|röklukt|afløbs|mad|fugt|källar|tobaks|cigarett|kloakk|muggen|röknings|urin|mug)?lugt(?:ede|er|en)?|doft(?:ar|ade|en)?|haju(?:a|inen|ista)?|tuoksu\w*)\b',
'hu':r'\b(?:szag(?:a|ot|ú|os|okat|ok|gal)?|illat(?:a|ú|os|ot)?)\b',
'other_latin':r'\b(?:miris(?:a|om)?|miros(?:ea|ul|uri)?|smird\w*)\b',
'el':r'\b(?:μυρωδι\w*|μυρωδ\w*|μύριζ\w*|οσμή|βρωμά\w*)\b',
'he':r'(?:ריח של|ריח רע|ריח חזק|הריח)',
'ar':r'(?:رائحة|رائحه|روائح|(?<![ء-ي])(?:ال)?ريح[هة])',
'hi':r'(?:बदबू|सुगंध|दुर्गंध)',
'sw':r'\bharufu\b',
'zh':r'异味|異味|氣味|气味|味兒|味儿|香氣|香气|聞起來|闻起来|聞到|闻到|聞得|闻得|油煙味?|油烟味?|[菸煙烟臭霉黴腥尿汗酸酒潮香糞粪膻怪騷骚焦鹹]味|香味|花香|桂花香|汗臭|脚臭|腳臭|柴火味|臭烘烘|发臭|發臭|腐臭|泥土味|塑料味|香水味|咖啡香|咖啡味|甲醛味|发霉的味|消毒水味|飯香|麵包香|茶香|香喷喷|香噴噴|散發出.{0,5}香|散发出.{0,5}香|很臭|太臭|恶臭|惡臭|有点臭|有點臭|臭氣|臭气|反味|返味|味道(?:很重|难闻|難聞|很大|好闻|好聞)|(?:屋内|屋內|房子|房間|房间|床單|床单|厕所|廁所|浴室|衛生間|卫生间|枕頭|枕头|被子|毛巾|下水道|室内|室內|洗手間|洗手间).{0,6}味道|(?:一股|有股|有点|有點|有些|有很重).{0,7}味道|(?:花|房間|房间|被褥|被子|床單|床单|毛巾|一進門|一进门)(?:都|里|裡|内|很|非常|好|特别|特別|超|也){1,4}香',
'ja':r'匂い|におい(?!て)|におっ|におう|ニオイ|(?<!面倒)臭い|臭く|臭っ|臭か|臭う|香り|カビ臭|たばこ臭|タバコ臭|くさかった',
'ko':r'냄새|냄세|악취|(?<![의방고성취상경지영])향기|(?<![의방고성취상경지영])향이|향긋|퀴퀴',
'th':r'กลิ่น|เหม็น|หอมมาก',
'vi':r'\b(?:mùi|hôi|thơm)\b',
'id_ms':r'\b(?:wangi|berbau|bau(?:nya)?|busuk)\b',
'tl':r'\b(?:mabaho|amoy)\b'}
# Multiple short scans are slower than one compiled matching operation.
# Restrict the matching language families by literal substrings. Does not infer speaker language.
import ahocorasick
triggers=[
('en','smell smelt odor odour stench stink stank stunk reek musty mustiness whiff scent aroma fragrance fragrant'),
('es','olor olía olia olió oler huele huelo apest hedor tufo aroma fragancia'),
('pt','cheiro cheira cheirou fedor fedid aroma'),
('fr','odeur sentait sentent pu puanteur senteur parfum relents'),
('de','geruch gerüc geruec riech roch gestank stank stink duft muffig müffel modrig'),
('nl','geur ruikt rook stonk stank stink muffe riool'),
('it','odor puzz profum maleodor tanfo olezzo'),('tr','koku kokt koka'),('ru','запах пахл пахн воня затх аромат вонюч'),
('pl','zapach smród śmierd pachni'),('cs_sk','zápach smrad vůně vôňa'),('nordic','lukt lugt doft haju tuoks'),
('hu','szag illat'),('other_latin','miris miros smird'),('el','μυρω μύρι οσμή βρωμά'),('he','ריח'),('ar','ريح رائح روائح'),('hi','बदबू गंध'),('sw','harufu'),
('zh','味 臭 聞 闻 香 油烟 油煙'),('ja','にお ニオ 臭 匂い 香り くさかった'),('ko','냄새 냄세 악취 향기 향이 향긋 퀴퀴'),('th','กลิ่น เหม็น หอม'),('vi','mùi hôi thơm'),('id_ms','wangi bau busuk'),('tl','mabaho amoy')]
aht=ahocorasick.Automaton();tr=collections.defaultdict(int)
for i,(k,s) in enumerate(triggers):
 for t in s.split():tr[t]|=(1<<i)
for t,v in tr.items():aht.add_word(t,v)
aht.make_automaton()
@lru_cache(maxsize=3000)
def _cached(mask):
 return re.compile('|'.join('(?P<'+k+'>'+CUES[k]+')' for i,(k,_) in enumerate(triggers) if mask & (1<<i)))
class Cue:
 def finditer(self,s):
  mask=0
  for m,b in aht.iter(s):mask|=b
  return _cached(mask).finditer(s) if mask else iter(())
 def search(self,s):return next(self.finditer(s),None)
CUE=Cue()

SEP=re.compile(r'[.!?;\n\r。！？；…]|<br\s*/?>')
NO_PRE=re.compile(r"""(?ix)
(?:\b(?:no|never|neither|without|non|not|zero|lacks?|free\Wof|nothing|didn'?t|can'?t|couldn'?t|could\snot|doesn'?t|don'?t|hasn'?t|wasn'?t|weren'?t|hardly|barely|lack\sof|could\sbarely)\b[\w ,'’-]{0,25}|
\b(?:sin|ning[uú]n|ninguna|no\s+hab[ií]a|no\s+hay|no\s+ten[ií]a|nada\s+de|sin\s+ningún|sem|nenhum|nem|n[aã]o\s+(?:tinha|havia|tem|senti|sentimos|ficou)|pas\s+(?:du\s+tout\s+)?d['e]|aucun[es]*|sans|ni|plus\s+d['e]|keine\w*|kein|ohne|nicht|nie|geen|niet|senza|nessun[oa]?|non\s+c'era|non\s+ho|nessun|inte|ingen|ikke|без|нет|не\s+было|brak|hiç|tidak\s+ada)\b[\w '’,-]{0,16}|
(?:没有|完全没|沒有|沒什麼|沒|無|没|无|毫无|闻不到|聞不到|不是|不會有|不会有|并无|未聞|未闻|一点也不|全く|まったく|전혀|ไม่มี|không\scó).{0,9})$""")
NO_POST=re.compile(r"""(?ix)^.{0,12}(?:\b(?:free\b|at\sall\W*$|was(?:n['’]?t|\snot)\s(?:an?\s)?(?:issue|problem|noticeable|there)|(?:is|was|were)\s(?:absent|nonexistent)|anything\b|nichts\b|nicht\b|geen\b|nie\b|yok\w*\b|olmadı\b|ingen\b|не\s+было|нет\b)|(?:も|は|が|など)?[し全くはがもいっさ]?(?:無し|ない|無い|なかった|ません|しない)|(?:가|는|도|이)?\s*(?:전혀\s*)?(?:없|안\s*나|나지\s*않)|(?:都|也|并|並)?(?:没有|沒有|不存在|闻不到|聞不到|全无))""")
REJECT=re.compile(r"""\b(?:smell (?:a rat|of success|of money|of victory|the roses|the coffee and wake)|smells like teen spirit|stop and smell|smell the roses|stinking rich|stinking hot|stinking bishop|stinking iris|stinking hellebore|stinking willie|smelly cat cafe|stink bugs?|stinkhorn|smell test|smelt (?:at|the|iron|metal|fish|furnace)|the smelt|smelt fishing|loss of smell|sense of smell|smell sensitive|odou?r control|scent[- ]free|fragrance[- ]free|perfumery tour|olfactory bulb|smell of adventure)\b|人情味|古色古香|香港味道|面倒臭|美味しい|文化气味""")
META=re.compile(r"""\b(?:other reviews?|previous (?:review\w*|comments?)|reviews? (?:mention\w*|said|saying|about|stated|complain\w*)|read (?:in|about|some|that)|as (?:noted|mentioned|stated) (?:in|by)|worried about|sensitive to|afraid of|allergic to|in the event of|if (?:you|one) (?:are|have|can|could|don't|do not|like|dislike|mind|hate)|if there (?:is|were)|come from reviews|other guests said|smoking (?:is )?(?:not )?allowed)\b|其他(?:评价|評論|评论)|之前(?:的)?(?:賓客|评论|評論)|看(?:到|了)(?:其他|之前)?(?:的)?(?:評價|评论)|口コミで|他のレビュー|다른 후기""")
NEG=re.compile(r"""(?ix)\b(?:smelly|stinky|bad|awful|terrible|unpleasant|offensive|gross|disgust\w*|overpowering|worst|unbearable|horrific|uncomfortable|foul|nasty|annoy\w*|bother\w*|horrid|moldy|mouldy|stinky|horrível|horrible|fatal|unerträglich\w*|ekelhaft\w*|stench|stink\w*|stank|stunk|reek\w*|musty|rancid|unwelcom\w*|pungent|mal(?:a|o)?[s]?|desagradable|feo|fea|pésimo|repulsivo|repugnante|malísimo|horrendo|nieprzyjemn\w*|brzydk\w*|smrod|apest\w*|hedor|ruim|terrível|desagradável|fedor\w*|mauvai\w*|puanteur|désagréable\w*|désag[r]?éable|pue|schlecht\w*|unangenehm\w*|gestank|muffig\w*|vies\w*|stonk|stank|puzza\w*|cattiv\w*|sgradevol\w*|kötü|воня\w*|неприятн\w*|smród|smrad\w*|dålig\w*|dårlig\w*|vies\w*|nepl[ăa]cut\w*|άσχημ\w*|ασχημ\w*|hôi|busuk|mabaho|nauséabond\w*|kellemetlen|nieprzyjem\w*|neugodan|modrig\w*|臭い)\b|كريه|سيئ|臭い|嫌な|非[常]*难闻|異味|异味|怪味|难闻|難聞|臭|霉味|黴味|困擾|困扰|刺鼻|不舒服|難受|难受|恶心|噁心|很差|くさい|嫌な|不快|気にな|악취|불쾌|심했|역겨|เหม็น""")
POS=re.compile(r"""(?ix)\b(?:great|clean|fresh|good|wonderful|lovely|heavenly|nice|amazing|beautiful|delicious|divine|sweet|pleasant|delightful|fantastic|incredible|soothing|relaxing|fragrant|enjoyed|loved|love|gorgeous|fabulous|awesome|welcoming|bon(?:ne)?s?|agréable\w*|délicieu\w*|bien|buen\w*|agradable|rico|delicioso|agradável|gostoso|cheiros\w*|guten?|gut|schön\w*|angenehm\w*|herrlich\w*|lekker\w*|heerlijk\w*|buon\w*|piacevol\w*|güzel|приятн\w*|wangi|thơm|profumat\w*|kellemes|gott|ładni\w*|plăcut\w*)\b|好闻|好聞|花香|清香|芳香|很香|好香|超香|香噴噴|香喷喷|いい匂い|良い香り|いい香り|좋은 향|향긋|หอมมาก""")
TIME={
'morning':r'\b(?:mornings?|at dawn|por la mañana|en la mañana|cada mañana|de manhã|pela manhã|matin\w*|morgens?|mattina|in de ochtend|утром|sabah)\b|早上|清晨|早晨|上午|朝起き|朝方|毎朝|아침|ตอนเช้า',
'afternoon':r'\b(?:afternoons?|por la tarde|en la tarde|à tarde|apr[eè]s[- ]midi|nachmittags?|pomeriggio|middag|днём)\b|下午|午后|午後|오후',
'evening':r'\b(?:evenings?|at dusk|al atardecer|soir\w*|abends?|sera|avonden?|вечером|akşam)\b|傍晚|夕方|저녁',
'night':r'\b(?:(?:at|by|every|all|throughout the|during the|each|one|last|in the|late at|the whole) night|nighttime|overnight|at midnight|por la noche|en la noche|de noche|cada noche|à noite|de noite|la nuit|de nuit|nachts|di notte|ogni notte|s nachts|gece\w*|ночью)\b|晚上|半夜|夜里|夜裡|夜间|夜間|凌晨|夜に|夜中|밤에|밤마다|กลางคืน'}
TIME={k:re.compile(p) for k,p in TIME.items()}
IN=r'\b(?:in|inside|throughout|within|into|entering|entered|all over|through)\s+(?:(?:the|our|my|this|that|their|an?|entire|whole|every)\s+){0,3}(?:apartments?|flats?|rooms?|bedrooms?|houses?|properties|property|units?|accommodation|home|studio|bathrooms?|kitchens?|place|hallways?|building|hotel|indoors?)\b|\b(?:rooms?|bathrooms?|bedrooms?|house|apartment|flat|place|studio|hallway|home|building) (?:itself |always |also |often |sometimes |initially |just |did |really |kind of |had (?:a |an )?(?:bad |musty |strong |slight |weird |funny |stale |terrible |foul |nice |lovely |good )?)?(?:smell\w*|reek\w*|stank|odou?r\w*|smelt|stink\w*)\b|\b(?:indoor[s]?|inside|en (?:el|la) (?:departamento|apartamento|habitaci[oó]n|cuarto|baño)|no (?:apartamento|quarto|banheiro)|dans (?:la chambre|l.appartement|le logement)|im (?:zimmer|haus|bad)|in der wohnung)\b|室内|室內|屋裡|屋里|房间|房間|一进门|一進門|窗户打开|打开窗户|開窗|房內|屋内|部屋|室内|방에서|방에 |ห้อง'
OUTDOOR=r'\b(?:outdoors?|outside (?:the |our |my )?(?:apartment|room|building|hotel|house|window|door)|on (?:the |our )?(?:street|terrace|balcony|beach|patio|sidewalk)|in (?:the |our )?(?:garden|park|street|air outside|yard))\b|街上|路上|户外|戶外|室外|阳台上|陽台上|ベランダ|야외'
SRC_OUT=r'\b(?:from|coming (?:from|in through)|through|wafting (?:up )?from|drifting (?:in )?from|emanating from)\s+(?:(?:the|our|a|an|nearby|adjacent|local|next door|open|street|busy|neighboring|neighbouring)\s+){0,3}(?:street|outside|road|windows?|factory|dumpster|air outside|restaurant|bakery|river|sea|beach|ocean|garden|construction|factory|sewage plant|traffic)\b|\b(?:from (?:the )?(?:bar|kitchen|cafe|café|shop) (?:below|downstairs|next door))\b|楼下的?|樓下的?|街道上|窗外|街边|街邊|从外面|從外面|外面飘|外面飄|外から'
SRC_IN=r'\b(?:from|in|emanating from|from inside|coming from|in the)\s+(?:(?:the|a|an|our|my|old|shower|bathroom|kitchen|toilet|bedroom|damp)\s+){0,3}(?:fridge|drains?|toilet|bedsheets?|bedding|pillows?|sink|sheets?|towels?|closet|pipes|mattress|air conditioner|shower|carpet|washing machine|sofa)\b|来自.{0,6}(?:马桶|厕所|地漏|卫生间|浴室|厨房)|來自.{0,6}(?:馬桶|廁所|浴室|廚房)|床上用品|地漏反味'
IN+=r"|\b(?:en (?:la|el) (?:casa|piso|dormitorio|alojamiento|interior)|no (?:imóvel|apê|apto|estúdio|interior)|na (?:casa|sala|cozinha)|dans (?:la maison|la salle de bain|la cuisine|les toilettes|le studio|le couloir)|in (?:camera|casa|bagno|cucina)|nell'appartamento|nel (?:bagno|monolocale)|in (?:de|het) (?:kamer|huis|appartement|badkamer)|im (?:badezimmer|schlafzimmer|appartement)|in der (?:küche|unterkunft)|в (?:комнате|квартире|доме|ванной|номере)|odada|evde|banyoda|في (?:الغرفة|الشقة|الحمام)|w (?:pokoju|mieszkaniu|łazience)|di (?:kamar|bilik)|trong (?:phòng|nhà))\b|房子里|房子裡|屋內|房內|一進房|一进房|房里|卧室里|進房間|卫生间里|开窗|打開窗戶|室內|室內|客室|室内|部屋|객실에서|숙소에서|방안에"
OUTDOOR+=r"|\b(?:en (?:la calle|el jardín|la terraza|el balcón|el patio)|na (?:rua|varanda|praia)|sur (?:la terrasse|le balcon)|dans (?:la rue|le jardin)|auf dem balkon|sul balcone|на улице|на балконе)\b|走在街|走在路|站在阳台|站在陽台|庭院里|公園裡|公园里"
SRC_OUT+=r"|\b(?:de (?:la calle|afuera|los restaurantes|la fábrica|la basura de la calle)|del (?:exterior|restaurante de abajo)|de la rue|de l'extérieur|du restaurant (?:en bas|du dessous)|da rua|do lado de fora|de fora|da fábrica|von draußen|von der straße|von draussen|dalla strada|dall'esterno|с улицы|из ресторана)\b|外面的|外頭飄|外面傳來|窗外|隔壁餐|从街上|從街上|밖에서 들어"
SRC_IN+=r"|\b(?:del (?:inodoro|lavabo|desagüe|baño)|de las (?:tuberías|sábanas|cañerías)|de los (?:desagües|drenajes)|do (?:ralo|banheiro|esgoto do banheiro)|dos ralos|des canalisations|de la douche|des toilettes|du lavabo|aus dem (?:abfluss|bad|badezimmer)|aus den abflüssen|dallo scarico|dal bagno|из (?:ванной|туалета|душа))\b|浴室传来|卫生间传来|浴室傳來|廁所傳來|厕所传来|排水口から|エアコンから|화장실에서 나는"
IN,OUTDOOR,SRC_IN,SRC_OUT=map(re.compile,[IN,OUTDOOR,SRC_IN,SRC_OUT])

# Explicit experience month only. No timing inferred by proximity to publication.
MONTH_WORDS = [
 'january february march april may june july august september october november december',
 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre',
 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro',
 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre',
 'januar februar märz april mai juni juli august september oktober november dezember',
 'gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre',
 'januari februari maart april mei juni juli augustus september oktober november december']
MNUM={m:i for names in MONTH_WORDS for i,m in enumerate(names.split(),1)}
MNUM.update(marco=3,fevrier=2,aout=8,maerz=3,setiembre=9)
DATE_LATIN=re.compile(r'\b('+'|'.join(sorted(MNUM,key=len,reverse=True))+r')\s+(?:(?:de|del|di|im|en)\s+)?(20[0-2][0-9])\b')
VISIT=re.compile(r"\b(?:stayed|visiting|visited|our stay|we went|travelled|traveled|checked in|alojamos|alojé|alojé|estuvimos|hospedamos|hospedé|nuestra estancia|nuestra estadía|fiquei|ficamos|hospedei|nossa estadia|nossa hospedagem|séjourné|notre séjour|mon séjour|séjournions|logé|übernachtet|unser(?:er)? aufenthalt|wir waren|soggiornato|nostro soggiorno|verbleven|ons verblijf)\b")
WHEN_EAST=re.compile(r'(20[0-2][0-9])\s*[年년]\s*(1[012]|0?[1-9])\s*[月월]')
VISIT_EAST=re.compile(r'(?:住在|住了|住过|住過|入住|來住|来住|来到|來到|住宿|旅行|到访|到訪|滞在|宿泊|泊ま|묵었|머물|숙박|방문)')
def when(s,pub):
 if not re.search(r'\b20[0-2]\d|20[0-2]\d\s*[年년]',s):return {}
 dates=set()
 for rx,visit,radix in [(DATE_LATIN,VISIT,34),(WHEN_EAST,VISIT_EAST,19)]:
  for x in rx.finditer(s):
   nearby=SEP.split(s[max(0,x.start()-radix):x.start()])[-1]+' '+SEP.split(s[x.end():x.end()+radix],1)[0]
   if not visit.search(nearby):continue
   dates.add((int(x[2]),MNUM[x[1]]) if rx is DATE_LATIN else (int(x[1]),int(x[2])))
 if len(dates)!=1:return {}
 y,m=next(iter(dates))
 if (y,m)>(pub.year,pub.month):return {}
 return dict(year=y,month=m,time_precision='month')
def context(s,match):
 a,b=match.span();prev=s[max(0,a-100):a];nxt=s[b:b+100]
 pre=SEP.split(prev)[-1];post=SEP.split(nxt,1)[0];anchor=match[0]
 return pre,anchor,post
def test_cue(pre,anchor,post,lang):
 if lang=='en' and anchor in ('stinky','smelly','stink','stinks','stank','stunk','reek','reeks','smell','smells','smelled','whiff of'):
  if re.search(r"\b(?:weather|airbnb|service|internet|wifi|wi-fi|customer service|communication|parking|traffic|location|public transport|situation|policy|experience|cancellation (?:fee|policy)|host|attitude|management|timing|job|prices?|deposit|response|transportation|check.in|views?|tv|life|signal|reception|network|system) (?:really |just |absolutely |also )?$",pre) and anchor in ('stinks','stink','stank','stunk'):return False
  if anchor in ('stinky','smelly') and (re.search(r"\b(?:called|puppy|pup|pups|dogs? (?:named|called)|named|cats? (?:named|called)|say hi to|say hello to|meet|doggy|willy(?: and| &)|willie(?: and| &))\s+$",pre) or re.search(r"^.{0,10}\b(?:the (?:two |little )?(?:dogs?|cats?)|their dogs?|our hosts?|their cats?|the hosts?|was adorable|the pup|loved us)\b",post)):return False
  if re.search(r"^.{0,12}(?:of (?:a )?(?:scam|fraud|hospitality|history|authenticity|culture|adventure|romance|luxury|money|freedom|nostalgia|success|the past)|like (?:a )?(?:scam|fraud)|[☆★✩⭐*]{2,}.{0,8}no (?:bad )?smell)",post):return False
 if lang=='fr' and anchor.startswith('sent') and re.search(r"(?:âme|esprit|ambiance|histoire|énergie|charme|hospitalité|présence|attention|vibe|atmosphère|chaleur humaine|volonté|confiance|hospitalité|amour|bienveillance|accueil|générosité|bonne volonté|authenticité|sens du détail|souci du détail|professionnalisme|sécurité|passion|vacances|envie|quartier|ville|accueilli|bienvenu|chez soi)",post[:27]):return False
 if lang=='pt' and re.search(r'(?:alérgic[ao]s? a|alergia a|sensível a|sensíveis a|alergia ao)\s*$',pre) and not re.search(r'(?:havia|muito|tinha|forte|tem um|há um)',pre+post[:23]):return False
 if lang=='hu' and anchor=='illat' and not re.search(r'\b(?:kellemes|jó|jo|friss|finom|isteni|volt|egy|nagyon|fogadott|van|tiszta|kicsit|minden|szép|szob\w*|hogy|már|rossz|és|elkép\w*|az|lakás\w*)\b',pre+' '+post):return False
 if lang=='en' and re.search(r"\b(?:i|we|you) (?:don.t|didn.t|do not|did not) know (?:if|whether)\b.{0,14}$",pre):return False
 if lang=='en' and re.search(r"\b(?:(?:sights?[, ]+(?:and )?sounds? and|sights? and|sights?,?)\s*|(?:had|have|may|can|could) (?:retain|store|absorb|trap|hold|produce|give off)\s*(?:(?:the|an?|any)\s+)?)$",pre):return False
 if lang=='fr' and anchor in ('sentait très','sentait fort','sentait très') and not re.search(r"(?:(?:bon|mauvais|fort|le |la |du |les |l'|une |la fumée|désagréable|fortement|renfermé|dégueulasse|propre|frais|l’humidité|appart\w*|logement|chambre|salle|maison|lits?|salle de bain|toilettes?))",pre[-13:]+' '+post[:27]):return False
 if lang=='ja' and (re.search(r'^(?:て|ても|ては|た|たり|・?ては|を感じな)',post) and anchor=='におい' or re.search(r'^(?:が|は|の|も)?(?:そこまで|ほとんど|全然|一切|あまり|何も)?(?:しません|しな|せず|なく|無し|なかっ|気になら|無く|無かった|きになら)',post) or re.search(r'面倒|めんど|めんどう|うさん|胡散|やぼ|辛気|嘘|水く|貧乏',pre[-5:])):return False
 if lang=='tl' and anchor=='amoy' and not re.search(r'\b(?:may|ang|yung|mayroong|ng|masamang|medyo|lang|pero|malakas|yong|mga|matapang|talagang)\s*$',pre):return False
 if lang=='de' and anchor=='roch' and (not re.search(r'\b(?:und|es|das|die|der|sehr|man|nicht|mal|im|wohnung|zimmer|hat|nach|war|hatte|er|sie|schon|auch|etwas|ein|eine|beim|dort|wie|muffig|gut|unangenehm)\b',pre+' '+post)):return False
 if lang=='es' and anchor=='olia' and not re.search(r'\b(?:mal|bien|mucho|poco|muy|todo|baño|olor|cuarto|casa|apartamento|habitaci[oó]n|horrible|limpio|rico|piso|bastante|fuerte)\b',pre+' '+post):return False
 if lang=='fr' and re.search(r"\b(?:pas|plus) (?:d['e]|la moindre|de mauvaise|du tout d['e]|une seule)\s*$",pre):return False
 if lang=='it' and re.search(r'\b(?:non (?:si )?(?:sentiva|aveva|era|c.era|avevamo|percepito)|senza alcun)\s*$',pre):return False
 if lang=='ko' and re.search(r'^(?:도|는|가|이)?\s*(?:전혀|별로|거의|하나도|일절|크게)?\s*(?:없|안\s*나|안\s*났|안\s*났|나지\s*않|나진\s*않|없이)',post):return False
 if lang=='zh' and re.search(r'(?:并不|並不|可能会有|不知道有没有|不會有|沒有任何|沒什麼|聞不出|闻不出|不曾有|不會聞到|不会闻到|无任何|沒有一點|没有一点|不会出现|避免)\S{0,5}$',pre):return False
 if lang=='ar' and re.search(r'(?:لا توجد|لا يوجد|بدون|لم يكن هناك|ما في|مافي)\s*(?:اي |أي )?(?:ال)?$',pre):return False
 if lang=='ru' and re.search(r'(?:никак\w+|ни одного|не было|без)\s*(?:посторонн\w+|неприятн\w+|особы\w+)?\s*$',pre):return False
 if lang=='en' and (re.search(r'\b(?:would|may|might|could) (?:also |sometimes )?(?:have (?:a |an )?|be (?:a |an )?)$',pre) or re.search(r'^(?:s)?\s+(?:are|is|were|was) (?:completely |really )?(?:gone|non-existent|no longer|not present)\b',post)):return False
 if lang=='en' and re.search(r'\b(?:bad|weird|any|funny|strange|unpleasant|musty|strong|chemical|awful|foul)?\s*(?:odou?rs?|smells?)\s+(?:that )?(?:others|people|other (?:guests|reviewers)|someone|some people) (?:had |have )?(?:complain\w*|mention\w*|said|noted|reported)\b',pre+anchor+post):return False
 target=pre[-58:]
 if lang=='pt':target=re.sub(r'\bno (?=(?:local|apartamento|quarto|banheiro|im[óo]vel|ar|ambiente|flat|piso|pr[ée]dio|studio|apto?|espaço|corredor|hall|condomínio|elevador|[úu]ltimo|primeiro|segundo|terceiro|colchão|hotel|lençol|interior|início|chuveiro|armário|sofá|centro|acesso|lugar|geral|final)\b)','em ',target)
 if (NO_PRE.search(target) or NO_POST.search(post[:45]) or REJECT.search(pre[-35:]+anchor+post[:42]) or META.search(pre+anchor+post)):return False
 if re.search(r"^(?:'s)?\s*(?:-?free\b|or taste (?:of|for)\b|of success\b|them on the|and taste of the food\b)|^ (?:any|a thing|nothing|anything)\b",post):return False
 if re.search(r"\b(?:any|some kind of the|worried (?:the|about)|reviews? regarding|reports? of|would not|no longer|other comments? about|lack of|about a possible)\s+$",pre):return False
 if re.search(r'(?:臭豆腐|臭美|臭名|有当地|传统的味道|懷舊的味道|人情味|古早味|没有味道|沒有味道|烟味都没有|異臭はしない|無臭|消臭|脱臭|面倒くさい)',pre[-8:]+anchor+post[:6]):return False
 if lang=='zh' and re.search(r'(?:好吃|早餐|美味|菜品|味道好极|餐点|甜点|吃起來|吃起来|咖啡味道|正宗)',pre[-8:]+anchor+post[:8]) and not re.search('臭|闻|聞|霉|菸|煙|烟',anchor):return False
 if lang in ('fr','es','de','pt','nl','it','tr','ru','ko','ja','id_ms') and re.search(r"^(?:.{0,10})(?:ne.{0,9}pas|não (?:existia|havia)|aucun|nada|kein\w*|gab es nicht|yoktu|não tinha|없었|안 나|안났|しません|しなかった|しなくて|なかった)",post):return False
 return True
def close_tags(pre,word,post):
 left=re.split(r',|\b(?:but|however|although|yet|also|and then|pero|excepto|except|salvo|mais|ma|aber|mas)\b|[，、]',pre)[-1][-55:]
 right=re.split(r',|\b(?:but|however|although|yet|also|and then|pero|excepto|except|salvo|mais|ma|aber|mas)\b|[，、]',post,1)[0][:55]
 s=left+word+right
 bad=bool(NEG.search(left[-26:]+word+right[:24]))
 good=bool(POS.search(left[-18:]+word+right[:16]))
 if re.search(r'\b(?:not (?:very )?(?:good|nice|pleasant|great)|doesn.t smell good|not the best|not great)\b|不好闻|不好聞',s):bad=True;good=False
 if re.search(r'\bnot (?:so |that |very )?(?:bad|unpleasant|strong)\b|不难闻|不難聞',s):bad=False;good=False
 if word in ('geruch','gerüche','roch','riecht','riechen','duft','gestank') and 'bad' in s:
  bad=bool(NEG.search((left[-26:]+word+right[:24]).replace('bad','')))
 if re.search(r'\b(?:feo|fea|mal[oa]?|unpleasant|awful|disgusting)\b',left[-15:]+word+right[:16]):bad=True;good=False
 if re.search(r'难受|難受|不舒服|難聞|难闻|受不了',pre[-20:]+word+post[:20]):bad=True
 if re.search(r'\b(?:strong|chemical|cigarette|unusual|damp|smoke|weird)\b',s) and good and bad:good=False
 if good and re.search(r"\b(?:smells?|smelled|smelt|odou?rs?|aromas?|fragrance)(?:\s.{0,12})?\s+(?:of |like )?(?:damp\w*|urine|cigarette\w*|smoke|mildew|sewage|sewer|mould\w*|mold\w*|drains?|garbage|dirty|sweat)\b|\b(?:damp\w*|urine|cigarette\w*|smoke|mildew|sewage|sewer|mould\w*|mold\w*|drains?|garbage|dirty|sweat)\s+(?:odou?rs?|smells?)\b|\b(?:olor (?:a |de )?(?:humedad|moho|tabaco|cigarr\w*|alcantar\w*)|cheiro (?:de |a )?(?:mofo|esgoto|cigarro|umidade))\b",s):good=False
 if re.search(r'\b(?:not (?:so |that |very |really )?(?:good|nice|pleasant|great|fresh|clean)|(?:smell|odor|odour) (?:is )?(?:ugly|gross|sickening))\b',s):bad=True;good=False
 mood='negative' if bad and not good else 'positive' if good and not bad else None
 # A coffee machine, restaurant or beach can be an unrelated amenity.
 s=re.sub(r'\bcoffee (?:maker|machine|table|pot|mug|facilities|shop)\b|咖啡机|咖啡機',lambda m:' '*len(m[0]),s)
 vals=find_terms(s,len(left),len(left+word))
 if vals:
  # Keep one per cue. Co-occurrence within a review is allowed across different cues.
  w=vals[0]
  if w=='animal' and 'urine' in vals:w='urine'
  if w in {'textile','toilet_bathroom','food_preparation','flower','coffee','ocean','vegetation','animal','air_conditioning'}:
   close=left[-22:]+word+right[:22]
   if w not in find_terms(close):w=None
  vals=[w] if w else []
 return vals,mood
def extract(s,pub=None,geograph=False):
 if not s:return None
 # Match on normalized Unicode to treat composed accents and width variants consistently.
 s=textnorm(html.unescape(s))
 if not s:return None
 sub=[];qual=[];hints=[];times=set();pl=set();src=set();langs=[]
 for match in CUE.finditer(s):
  pre,word,post=context(s,match)
  lang=match.lastgroup
  if geograph and lang!='en':continue
  if not test_cue(pre,word,post,lang):continue
  if lang=='id_ms' and word=='bau' and not re.search(r'\b(?:kamar|bilik|agak|air|bantal|mandi|ber|sangat|ada|tidak|tak|busuk|bising|asap|kurang|bau|cuma|rokok|di|nya|sikit|toilet|rumah|tapi|suka|kurang|kasur|juga|apek)\b',pre[-45:]+' '+post[:42]):continue
  if lang=='ko' and re.search(r'(?:의향|방향|경향|취향|영향|향이 있|향이있)',pre[-6:]+word+post[:6]):continue
  if lang=='en' and word=='smelt' and re.search(r'\b(?:fish|iron|foundry|furnace|steel|ore|works|bronze|zinc|copper)\b',pre+post):continue
  if lang=='de' and re.search(r'\b(?:saint|st\.?|san|rue|rue de|quartier)\s+$',pre) and word=='roch':continue
  if lang=='es' and word in ('olía','olia','oler') and re.search(r'(?:host|anfitriona|excellent|gracias|helpful|thanks|thank you|lovely|friend|great|muy amable|amazing|accommodating|responsive|contact)',pre+post):continue
  if lang=='pt' and word.startswith('aroma') and pre.endswith('não '):continue
  t=pre+word+post
  if geograph and not geo_experience(t):continue
  vals,mood=close_tags(pre,word,post);sub.extend(vals)
  if mood:qual.append(mood)
  if IN.search(t):pl.add('indoor')
  if OUTDOOR.search(t):pl.add('outdoor')
  if SRC_IN.search(t):src.add('indoor')
  if SRC_OUT.search(t):src.add('outdoor')
  for p,rx in TIME.items():
   if rx.search(t):times.add(p)
  langs.append(lang)
 if not langs:return None
 def pick(s):return next(iter(s)) if len(s)==1 else None
 obj={'odor_status':'text_mention','pleasantness':pick(set(qual)),'source_location':pick(src),'perception_location':pick(pl),'time_of_day':pick(times),'extraction_rule':'caption_experience' if geograph else 'review_affirmative_cue','evidence_language':langs[0]}
 if len(set(langs))>1:flag(obj,'multiple_cue_languages')
 if len(pl)>1 or len(src)>1:flag(obj,'multiple_settings')
 if len(set(qual))>1:flag(obj,'mixed_valence')
 if len(times)>1:flag(obj,'multiple_dayparts')
 if pub and not geograph:obj.update(when(s,pub))
 if not obj.get('time_precision'):obj['time_precision']='daypart_only' if obj['time_of_day'] else 'unknown'
 put(obj,sub,'unknown_foul' if obj['pleasantness']=='negative' else 'unspecified')
 if not sub:flag(obj,'no_specific_odor_term')
 return obj
GEO_EXPERIENCE=re.compile(r"""\b(?:can|could|did|may|i|we|you|he|one|she|it|they)\b.{0,19}\b(?:smell(?:ed|t|ing|s)?|smelt|reek\w*|whiff|odou?r|stench|stink\w*|stank|scent)\b|\b(?:the|a|an|this|its|that|strong|distinct\w*|pungent|foul|powerful|lovely|beautiful|sweet|awful|musty|heady|wonderful|unpleasant|pleasant|delicious|great|horrible|overpowering|faint|rich|noticeable)\s+(?:smell|odou?r|stench|stink|aroma|fragrance|scent|whiff|reek)\s+(?:of|from|in|was|is|here|waft\w*|permeat\w*|fill\w*|drift\w*|at|on|as|off|when|around|that|coming|lingers?)\b|\b(?:smelt|smelled|reeks?|smells? like|smells? of|stinks? of|stank|stunk|wafting (?:across|over))\b""")
GEO_BAD=re.compile(r'\b(?:name[ds]?|known as|apparently|used to|legend|said to|may well|could have|must have|imagine|almost smell|probably|reputedly|supposedly|smell the roses|to smell|so[- ]called|stinking iris|smell of (?:victory|success|money|freedom|history|fear)|if only|smell-o-vision|smellies|smelly alley|smelly lane|might smell|would smell|penny|presumably|smelt ?mill\w*|smelt (?:works?|houses?|buildings?|flue|pot|pond|place|site|beck|hills?|mines?|copper|mill|ore|sands?)|(?:gold|iron|metal|lead|zinc|ore|ore was|tin|copper|fish) smelt|stank (?:house|glen|farm|wood|hill|green|lane|burn|road|valley|plantation|end|cottage|bridge|beck|loch|bank|fell|street|woodland)|the stank|the stanks|reek (?:sunday|mountain|district|road|lane|hill|water|beck|house|valley|wood)|the reek\b(?! of)|stench (?:pipes?|poles?|posts?|shafts?|stacks?)|stink (?:pipes?|poles?|posts?|shafts?|stacks?|bugs?)|smell of (?:a )?battle|(?:dogs?|hounds?|puppies|puppy|cats?|animals?|foxes|cattle|horses?|pigs?|deer|sniff\w*)|smelting|smell the sea from here\?|as if|according to|can you|i wonder|would have|might have|is supposed to|sometimes said|noted for|related to|said that|stank lane|stank wood|smell of money|homage)\b|\b(?:1[0-9]{3})\b')
GEO_HIGH=re.compile(r"\b(?:i|we|i've|we've|i'd|we'd|me|my|our)\b.{0,52}\b(?:smell\w*|smelt|whiff|odou?rs?|aroma|scent|fragrance|stench|stink\w*|reek\w*|stank|stunk)\b|\b(?:smell\w*|smelt|whiff|odou?rs?|aroma|scent|fragrance|stench|stink\w*|reek\w*|stank|stunk)\b.{0,47}\b(?:i|me|my|our|we|us|on this (?:day|occasion|visit)|when (?:passing|walking)|here today|from here|today|on the day|in the (?:air|breeze)|whilst walking)\b|\b(?:there (?:was|is|was also)|the air (?:was|is)|a (?:strong|faint|pungent|powerful|sweet|lovely|distinctive|distinct|delicious|wonderful|pleasant|unpleasant|overpowering|beautiful|characteristic))\b.{0,32}\b(?:smell\w*|smelt|whiff|odou?rs?|aroma|scent|fragrance|stench|stink\w*|reek\w*|stank|stunk)\b|\b(?:the (?:smell|scent|aroma|stench|stink|odour|fragrance) (?:of .{2,32} )?(?:was|is|lingered|fills?|permeat\w*|drift\w*|waft\w*|pervade\w*)|(?:can|could) (?:clearly |easily |still |really |even |certainly |also |actually )?(?:smell|catch a whiff of))\b")
def geo_experience(t):
 if not GEO_HIGH.search(t) or re.search(r'\b(?:if (?:you|one|we|only|i)|think you|sights?|whiff of (?:nostalgia|the past|romance|history)|written|writing|memories of|i am told|designed to|chosen to|told|read|warns?|quoted|lyrics?|poem|poet|decline\w*|may have|would|might|must have|thought to|supposed|reminded of|just about imagine|[0-9]{3,4}|picture could|photograph could|picture can)\b',t):return False
 if not GEO_EXPERIENCE.search(t) or GEO_BAD.search(t):return False
 if re.search(r'\b(?:stank|smelt|reek)\b',t) and not re.search(r'\b(?:reek of|(?:i|we|could|it|which|that|really|air|you|they|place|here|there|water|whole area|strongly|road|stream|and) (?:smelt|stank)|(?:stank|smelt) (?:of|like|very|foul|strongly|bad|terrible|quite|delightful|good|a bit|lovely))\b',t):return False
 if re.search(r'\b(?:sense of|ability to|dogs?|predators?|towards?|follow(?:ing)? the scent|scent of prey|hunting|foxhunt|smell[\s-]o[\s-]vision|smell(?:y|s)? (?:lane|road|corner|alley|hill|bridge|house|bay|street|woods?))\b',t):return False
 return True

