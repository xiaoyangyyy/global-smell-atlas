"""Keep explicit olfactory traits. They do not establish the ambient smell at the coordinates."""
from core import *
import numpy as np
from ontology import put
# A mention must have substantive context. Never search the taxon name or tag list.
patterns={
 'en':r'\b(?:smell(?:s|ing|ed|y)?|smelt|scent(?:s|ed)?|odour\w*|fragrant|fragrance|stank|stinks|stench|stinky|reeked|reeks|whiff)\b',
 'es':r'\b(?:olor(?:es)?|huele[n]?|ol[ií]a[n]?|fragancia|hedor|maloliente|apesta)\b',
 'fr':r'\b(?:odeurs?|odorants?|odorantes?|parfum(?:é[es]?|[és]es?)?|sentait|puait|puanteur)\b',
 'pt':r'\b(?:cheir[ao]\w*|perfumad[oa]s?|fragrância|fedor)\b',
 'it':r'\b(?:profum[oi]|odori|odore|profumat[iae]|puzza)\b',
 'de':r'\b(?:geruch\w*|duft\w*|riecht|roch|gestank)\b',
 'nl':r'\b(?:geur\w*|ruikt|reuk|stank)\b',
 'ru':r'\b(?:запах\w*|пахн\w*|аромат\w*|воняет)\b',
 'tr':r'\b(?:koku\w*)\b','pl':r'\b(?:zapach\w*|pachnie)\b','cs':r'\b(?:vůně|voní)\b',
 'nordic':r'\b(?:lukt\w*|doft\w*)\b',
 'id_ms':r'\b(?:bau\w*|harum|wangi|berbau)\b','tl':r'\b(?:mabango|amoy)\b',
 'ja':r'匂い|香り|におい|臭い|香味','zh':r'气味|香氣|氣味|香气',
 'ko':r'냄새|향기','th':r'กลิ่น','hi':r'गंध|सुगंध|खुशबू','ar':r'رائحة|عطر','he':r'ריח',
 'und':r'\b(?:odors?|aroma|aromático)\b'}
CUE=re.compile('|'.join('(?P<'+k+'>'+p+')'for k,p in patterns.items()))
REJECT=re.compile(r"(?:wangi (?:creek|falls|river|beach|road|walk|point|park|reserve)|(?:jalan|desa|pulau|desa|taman|bukit) wangi)|usually eaten|suele(?:n)? (?:tener|ser)|se utiliza|utilizada como|normalmente|produce[n]? (?:an?|un) |(?:herbal|medicinal) uses|used (?:for|as|to)|ciri[- ]ciri|memiliki ciri|gambar [0-9]|beraneka warna|dipakai|常作|本种|该种|◦|科學家|科学家|這些|这些|用于|多數|大多数|本種|特征[:：]|一般的|功效|含有|被称为|生长习性|主要用途|特徵[:：]|常見於|有毒性|https?://|www\.|©|wikipedia|wikispecies|iucn|according to|literature|described as|field guide|is a species of|is a genus|supposed|reportedly|species account|et al\b|said to|known (?:as|for)|reference:|native to|is commonly|common name|copied from|from the internet|as the name|latin name|common names?|smell-o-vision|common in|cultivar description|can be distinguished|scent[- ]?mark|scent glands?|pheromon|sniffing around|sense of smell|smell of (?:its|their) prey|olfactory receptor|smell of fear|scent posts?|fragrant orchid|fragrant agrimony|fragrant bedstraw|fragrant sumac|fragrant (?:water[- ]?lily|plantain|[a-z]+) \(|sweet[- ]scented (?:bedstraw|geranium|jasmine|orchid)|fragrant (?:tree|shrub|herb) (?:is|native)|scent bait|camera trap|scent trail|smelt (?:fish|spawning)|feel free to|не нюхал|名の由来|別名|と言われ|といわれ|onnait à|on peut reconnaître|conocida como|como su nombre")
NEG=re.compile(r"\b(?:no|not|ingen|inget|inte|ikke|ingen|ej|utan|without|nothing|unscented|odorless|odourless|uncertain|maybe|lack\w*|forgot|forget|lost|unable|can't|cannot|couldn['’]?t|didn['’]?t|doesn['’]?t|wasn['’]?t|don['’]?t|wish|wonder|is there|has anyone|should|would|if|might|may|must be|usually|often|presumably|possibly|except|probably|apparently|likely|told|never|tomorrow|rumoured|reported|can have|usually|typically|will|none|absent|whether|keine?\w*|nicht|ohne|nichts|vergessen|soll\w*|weder|nicht|kein|sans|aucun\w*|pas|rien|nulle?|oubl\w*|ne sais|il paraît|peut|sin|nunca|ning\w*|non|senza|sem|não|nunca|nada|nein|geen|niet|zonder|не|без|нет|никакого|отсутств\w*|yok|değil|brak|nie|tidak|tak|tanpa|ga|nggak|hindi|walang)\b|ない|なかった|せず|忘れ|無臭|なし|らしい|そうです|ようです|ありません|不确定|没有|沒有|無味|沒聞|没闻|無香|不香|无香|不明|없|않|ไม่|لا رائحة|بدون|بلا رائحة|\?|？")
QUALITY=re.compile(r"\b(?:very|very\s+light|super|so|quite|highly|intens\w*|pungent|mild|musky|rank|weird|unusual|distinct\w*|characteristic|faint\w*|interesting|fresh|beautiful\w*|wonderful\w*|strong\w*|divine|lovely|bad|terrible|fishy|good|gorgeous|heavy|floral|powdery|foul|putrid|earthy|odd|noticeable|delicate|awful|rotten|mushroomy|farinaceous|marzipan|slight\w*|pleasant\w*|unpleasant\w*|delightful|sour|sweet\w*|fruity|spicy|delicious|loud|fascinating|fabulous|powerful|intoxicating|amazing|awesom\w*|specific|v\.? strong|aromatic|dank|loving|love[sd]?|subtle|perfum\w*|heavenly|ammonia|anise\w*|almond\w*|garlic\w*|pine|lemon\w*|citr\w*|mint\w*|chocolate|licorice|camphor|ginger|carrot|menthol|honey|cinnamon|pepper\w*|apple|coconut|cucumber|lilac|vanilla|onion\w*|jasmine|fish|melon|soap|lavender|bread|radish\w*|resin\w*|potato\w*|chlorine|curry|pear|coriander|cherry|fuel|burnt|bitter|tannin|clove\w*|mealy|indistinct|sickly|waxy|bleach|rauch|duftend|stark\w*|sehr|süß\w*|süss\w*|angenehm\w*|unangenehm\w*|merkwürdig\w*|deutlich\w*|leicht\w*|lecker|ganz|intensiv\w*|auffällig\w*|übel\w*|typisch\w*|aromatisch\w*|schön\w*|schwach\w*|nur leicht|hässlich|fruchtig\w*|schokolad\w*|honig\w*|fort\w*|pungente|forte|fortissimo|molto|très|tres|extrêmement|doux|douce|agréable|désagréable|mauvaise|bon\w*|puissant\w*|léger\w*|beau\w*|délic\w*|caractéristique|sucré\w*|assez|particuli\w*|fuerte\w*|muy|rico|deli\w*|lindo|agrad[aá]\w*|desagrad\w*|dulce|mal|buen\w*|muito|bastante|adocicad\w*|doce|suave|particular|caracter[íi]stic\w*|bastante|bom|ruim|bad|smerig|sterk\w*|lekker\w*|heerlijk\w*|duidelijk|heftig|zoet\w*|sterke|onaangenaam|приятн\w*|сильн\w*|очень|неприятн\w*|сладк\w*|слаб\w*|специфич\w*|характерн\w*|резк\w*|очень|хорош\w*|лимон\w*|очень|bardzo|mocn\w*|przyje\w*|siln\w*|krásn\w*|sladk\w*|güzel|çok|keskin|gott|sangat|khas|menyengat|sekali|harum|wangi|mabango)\b|良い|よい|いい|強い|甘い|甘く|独特|すご|香っ|した|します|しました|很香|浓郁|濃郁|浓烈|濃烈|清香|淡淡|明显|明顯|好闻|好聞|难闻|難聞|特殊|强烈|強烈|刺鼻|향긋|강한|진한|좋은|좋다|หอม|قوية|جميلة|طيبة|قوي|كريهة|बहुत")
LINK=re.compile(r"\b(?:smell(?:ing|ed|s)?|smelt|stank|reek(?:s|ed)?|scent|odou?r|whiff|stench|fragrance)\s+(?:(?:a (?:little|bit)|rather|just|a lot|somewhat|exactly|slightly|kind of)\s+)?(?:of|like)\s+\w{2}|\b(?:i|we|i've|my wife|on arrival|yesterday|today)\b.{0,17}\b(?:smell(?:ed)?|smelt|noticed the (?:scent|odor|odour))\b|\b(?:had|gave off|has|emitted|have)\s+(?:a |an )?(?:\w+ ){1,2}(?:smell|odor|odour|fragrance|scent)\b|\b(?:od[eou]ur|odeur|olor|cheiro|aroma|odor|odore|profumo|geur|parfum|fragancia|senteur|huele|olía|sentait|apesta|ruikt)\s+(?:[aà]|d[eiu]|le|la|del|como|da|van|naar)\s+\w{2}|(?:odeur|parfum) d'\w{2}|\b(?:geruch|duft|riecht|roch|duftet\w*)\s+(?:\w+ )?nach \w{2}|\b(?:запах|пахнет|пахнут|пахло|аромат)\s+\w{4}|(?:のような|ような|みたいな|の)(?:香り|匂い|におい)|(?:香り|臭い|におい|匂い)が(?:あり|しま|した)|(?:闻到|聞到|散发|散發).{0,9}(?:香氣|香气|氣味|气味)")
HANDLED=re.compile(r"\b(?:rub\w*|cut(?:ting)?|crush\w*|break\w*|broke\w*|scratch\w*|squeez\w*|bruis\w*|squish\w*|dried|slice\w*|grind\w*|ground up|(?:after|post)[ -]collection|handeled|picked|split|snap\w*|plucked|torn|handled|boil\w*|drying|geschnitt\w*|zerrieb\w*|zerreib\w*|frott\w*|froiss\w*|écras\w*|coup\w*|aplast\w*|frotar|tritur\w*|cortar|esmag\w*|amass\w*|растир\w*|разрез\w*|kneus\w*)\b|揉|潰|砕|切|折る|搓|碾")
MOOD_POS=re.compile(r'\b(?:nice|pleasant|wonderful|delicious|heavenly|beautiful|amazing|delightful|lovely|divine|gorgeous|agréable|agradable|agradável|lecker|angenehm|heerlijk|приятный|güzel)\b|いい香り|好闻|好聞')
MOOD_NEG=re.compile(r'\b(?:bad|unpleasant|stench|foul|terrible|awful|horrible|stinky|disgusting|unpleasantly|stinks|nasty|sickening|maloliente|desagradable|désagréable|unangenehm|неприятный)\b|难闻|難聞')
TERMS=[
 ('carrion',r'\b(?:carrion|rotting flesh|dead (?:animal|rat|mouse)|cadaver)\b'),
 ('sulfur_rotten_egg',r'\b(?:sulphur\w*|sulfur\w*|rotten eggs?)\b'),
 ('ammonia',r'\b(?:ammoni\w*)\b'),('chlorine_bleach',r'\b(?:bleach|chlorin\w*)\b'),
 ('scent_product',r'\b(?:perfum[ey]|soap\w*|aftershave)\b'),
 ('urine',r'\b(?:urine|cat pee|piss)\b'),('fecal',r'\b(?:feces|faeces|poop|dog poo|dog shit)\b'),
 ('spices',r'\b(?:spic[yie]\w*|garlic|curry|cinnamon|cloves?|anise\w*|pepper\w*|anis|knoblauch)\b'),
 ('fish_seafood',r'\b(?:fishy|fish|crab|shrimp|seafood|poisson|pescado)\b'),
 ('coffee',r'\b(?:coffee|café|kaffee)\b'),
 ('bakery',r'\b(?:bread|baker[yies]|dough)\b'),('earth_rain',r'\b(?:earthy|earth|soil|petrichor)\b'),
 ('mould_musty',r'\b(?:musty|mouldy|moldy|damp cellar)\b'),
 ('flower',r'\b(?:flowers?|blooms?|floral|blossom\w*|flor\w*|rose[s]?|fleurs?|blüten?\w*|bloem\w*|jasmine|lilacs?|цвет\w*)\b|花'),
 ('vegetation',r'\b(?:leaves|leaf|foliage|resin\w*|needles|eucalyptus|h[ie]erb\w*|mint\w*|grass\w*|wood\w*|pine|hojas?|folhas?|feuilles?|bl[äa]tt\w*|лист\w*)\b|叶|葉'),
 ('unknown_sweet',r'\b(?:sweet\w*|dulce|süß\w*|süss\w*|sucré\w*|doce|adocicad\w*)\b|甘い')]
TERMS=[(k,re.compile(p))for k,p in TERMS]
def classify(t):
 if re.search(r'^(?:i remember|in my memory)|\b(?:boiled|in hot water|when heated)\b',t):return None
 if REJECT.search(t)or t.count('。')>25:return None
 for m in CUE.finditer(t):
  s=m.start();e=m.end()
  left=re.split(r'[.。!;\n]',t[max(0,s-78):s])[-1];right=re.split(r'[.。!;\n]',t[e:e+68])[0]
  segment=left+m[0]+right
  if NEG.search(segment):continue
  if re.search(r'[- ](?:scented|smelling) (?:orchid|weed|mushroom|bedstraw|grass|fern|bark|gum|eucalyptus|boronia|shrub|tree|geranium)\b|\b(?:stink bug|smell the flowers|fragrant orchid|strong[- ]smelling (?:plant|herb) with|smell like this|smell of (?:this|it|them)\b\s*$)',segment):continue
  ctx=left[-27:]+m[0]+right[:27]
  linked=LINK.search(segment) is not None
  if not linked and not QUALITY.search(ctx):continue
  if re.search(r'\b(?:descrit|specimens? (?:were )?not|may contain|in this species|naturally|typically|sometimes described|it is said|it is believed|said to|can sometimes|can produce)\b',segment):continue
  if len(segment)<8 and m.lastgroup not in ['ja','ko','zh']:continue
  if len(t)>800 and not re.search(r"\b(?:we|i|my|observed|noticed|collected|here|today|found|je|j'ai|me|ich|heute|moi|yo|eu|я)\b",t):continue
  if m[0] in ('bau','parfum','aroma','fragrant','fragrance','scented','scent','duft')and not linked and not QUALITY.search(left[-20:]+right[:20]):continue
  if m[0] in ('wangi','harum') and not re.search(r'\b(?:berbau|bau|sangat|sekali|amat|semerbak|bau[an]|wanginya|keharuman)\b',ctx):continue
  if m[0]=='roch'and not re.search(r'\b(?:nach|geruch|süß|süss|stark|unangenehm|angenehm|lecker)\b',ctx):continue
  if m[0]=='scented' and ('-' in left[-2:] or '–' in left[-2:])and not linked:continue
  terms=[k for k,rx in TERMS if rx.search(ctx)]
  positive=MOOD_POS.search(ctx);negative=MOOD_NEG.search(ctx)
  mood='positive' if positive and not negative else 'negative' if negative and not positive else None
  return m.lastgroup,terms[:1],mood,bool(HANDLED.search(t)),s,e
 return None
