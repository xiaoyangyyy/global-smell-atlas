"""Create a standalone, local-only field collection form and an empty import template."""
from core import *
from ontology import TAX
import pycountry
HTML=r'''<!doctype html>
<html lang="zh-Hans"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'">
<title>现场记录 · 全球城市气味时空图谱</title>
<style>
:root{color-scheme:light;--green:#105548;--ink:#172f2d;--muted:#45615b;--line:#cadbd4;--paper:#f5f6ef;--gold:#d4b956}
*{box-sizing:border-box}body{font:15px/1.6 'Microsoft Yahei',system-ui,sans-serif;margin:0;color:var(--ink);background:var(--paper)}
main{width:min(100% - 28px,920px);margin:28px auto 60px}header{display:flex;gap:16px;align-items:center;background:var(--green);color:white;padding:24px 28px;border-radius:18px}
#mark{flex:0 0 46px;color:#e3c76c}h1{font-size:clamp(21px,3.6vw,32px);margin:2px 0 0;line-height:1.3}
small,.hint{color:var(--muted);font-size:13px}header small{color:#dcebe7;letter-spacing:.12em}
h2{font-size:18px;margin:0 0 12px}section{border:1px solid var(--line);border-radius:16px;padding:20px 24px;margin:14px 0;background:white}
label{display:flex;flex-direction:column;gap:6px;font-weight:600;font-size:14px}
input,select,button{font:inherit;min-width:0;border:1px solid #b6cdc3;border-radius:9px;padding:10px;color:var(--ink);background:white}
input,select{width:100%;font-weight:400}input:focus,select:focus,button:focus{outline:3px solid #d4b956;outline-offset:2px}
button{font-weight:600;cursor:pointer;padding:10px 16px}button:disabled{cursor:default;opacity:.52}button.go{color:white;background:var(--green);border-color:var(--green)}
button:not(:disabled):hover{background:#e3f0e9;color:var(--green)}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px 22px}.span{grid-column:1/-1}
.row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.row strong{margin-right:auto}
p{margin:12px 0 0}.lead{margin:16px 4px}.num{color:var(--green);font-variant-numeric:tabular-nums}
#status{color:#6f4511;font-weight:600}#status:empty{display:none}#snap{margin-top:12px;overflow:auto;max-height:260px}
table{width:100%;font-size:13px;border-collapse:collapse;text-align:left;white-space:nowrap}td,th{padding:7px;border-top:1px solid var(--line)}th{color:var(--muted)}
@media(max-width:650px){.grid{grid-template-columns:minmax(0,1fr)}header,section{padding:18px}#mark{display:none}main{margin-top:14px}}
</style></head><body><main>
<header><svg id="mark" aria-hidden="true" viewBox="0 0 64 72" fill="none" stroke="currentColor" stroke-width="3.8" stroke-linecap="round"><path d="M8 50 Q20 44 12 33 T22 9M28 52 Q41 45 31 26 T40 4M48 50 Q60 44 52 33 T57 12M8 61Q32 72 56 61"/></svg>
<div><small>GLOBAL SMELL ATLAS　/　FIELD LOG</small><h1>现场气味记录</h1></div></header>
<p class="lead">每次观察填一条。没闻到气味也可以记录。数据只留在当前标签页，关闭前请导出 CSV。页面不联网，不收集身份信息。</p>
<form id="form">
<section><h2><span class="num">01　</span>观察时间与地点</h2>
<div class="grid">
<label>现场当地时间 *<input type="datetime-local" required step="60" id="when"></label>
<label>当时与 UTC 的时差 *<input required id="offset" pattern="[+\-][0-9]{2}:[0-9]{2}" placeholder="+08:00"></label>
<label>国家或地区代码 *<input id="country" required pattern="[A-Za-z]{2}" maxlength="2" list="countries" placeholder="两位字母代码，如 CN"><datalist id="countries"></datalist></label>
<label>城市 *<input id="city" required maxlength="80" autocomplete="off" placeholder="只填城市名"></label>
<label>纬度（可选）<input type="number" min="-90" max="90" id="lat" step="any" inputmode="decimal"></label>
<label>经度（可选）<input type="number" min="-180" max="180" id="lon" step="any" inputmode="decimal"></label>
<label>场所类别 *<select required id="place"></select></label>
<label>你闻到气味时所在的环境 *<select id="perception" required><option value="">请选择</option><option value="indoor">室内</option><option value="outdoor">室外</option><option value="mixed">室内外过渡处</option></select></label></div>
<p class="hint">时间初值按本机时钟填写，补录时请核对当地时差。位置请使用 WGS 84，经纬度成对填写，只保留三位小数。请勿输入住址、门牌和人名。</p></section>
<section><h2><span class="num">02　</span>你闻到了什么</h2><div class="grid">
<label>主要气味 *<select id="odor" required></select></label>
<label>强度 *<select id="score" required><option value="">请选择</option><option value="0">0　未闻到</option><option value="1">1　极弱</option><option value="2">2　弱</option><option value="3">3　清晰</option><option value="4">4　强</option><option value="5">5　很强</option><option value="6">6　极强</option></select></label>
<label>愉悦度<select id="mood"><option value="">未评价</option><option value="negative">不愉快</option><option value="neutral">中性</option><option value="positive">愉快</option></select></label>
<label>推测气味来自哪里<select id="source"><option value="">无法判断</option><option value="indoor">室内</option><option value="outdoor">室外</option></select></label>
<label>观察持续时间<select id="duration"><option value="">未记时</option><option value="lt_1_min">不足 1 分钟</option><option value="1_to_10_min">1 至 10 分钟</option><option value="gt_10_to_60_min">超过 10 分钟至 1 小时</option><option value="gt_60_min">超过 1 小时</option></select></label></div>
<p class="hint">强度记录你的主观感受。没有依据时把来源留为“无法判断”。</p>
<div class="row" style="margin-top:16px"><button type="submit" class="go">加入本次记录</button><button type="button" id="now">使用当前时间</button></div><p id="status" role="status" aria-live="polite"></p></section>
</form>
<section><div class="row"><strong>当前共 <span class="num" id="n">0</span> 条</strong><button id="undo" disabled>撤回上一条</button><button class="go" id="save" disabled>导出 CSV</button></div><div id="snap"></div>
<p class="hint">导出包含本页所有记录，重复下载请按 record_id 去重。当前表单不会把你的记录自动并入研究数据。</p></section>
</main><script>
const fields=@@FIELDS@@,codes=@@CODES@@,tax=@@TAX@@
const $=id=>document.getElementById(id),rows=[]
const places={'':'请选择',street:'道路或广场',park:'公园或绿地',waterfront:'水岸或海滩',residential:'居住区',industrial:'工业区',school:'学校',market:'市场',retail:'零售或商场',restaurant:'餐饮店',cafe:'咖啡店',transit:'车站或交通工具',lodging:'住宿场所',office:'办公场所',farm:'农田或养殖区',other:'其他'}
for(const [value,label] of Object.entries(places))$('place').add(new Option(label,value))
for(const [value,label] of Object.entries(codes))$('countries').append(new Option(label,value))
$('odor').add(new Option('请选择',''))
for(const [value,[cat,text]]of Object.entries(tax))$('odor').add(new Option(text,value))
const pad=v=>String(v).padStart(2,'0')
function now(){
 const d=new Date(),z=-d.getTimezoneOffset()
 $('when').value=[d.getFullYear(),pad(d.getMonth()+1),pad(d.getDate())].join('-')+'T'+pad(d.getHours())+':'+pad(d.getMinutes())
 $('offset').value=(z<0?'-':'+')+pad(Math.floor(Math.abs(z)/60))+':'+pad(Math.abs(z)%60)
}
function fieldValue(id){return $(id).value.trim()}
function record(){
 const when=fieldValue('when'),off=fieldValue('offset'),city=fieldValue('city'),cc=fieldValue('country').toUpperCase(),sub=fieldValue('odor'),sc=fieldValue('score')
 if(!Object.hasOwn(codes,cc)||!city||/^[=+@\-\t\r\n]/.test(city)||/[0-9]{4}|[<>@]/.test(city))throw Error('请核对国家或地区代码和城市名。')
 if(!/^[+-](?:0\d|1[0-4]):[0-5]\d$/.test(off)||Math.abs(Number(off.slice(0,3)))*60+Number(off.slice(4))>840)throw Error('时差请使用 ±HH:MM 格式。')
 const d=new Date(when+off)
 if(!Number.isFinite(d.valueOf())||d.valueOf()>Date.now()+300000||when.length!==16)throw Error('请核对观察时间，避免填写未来时刻。')
 const a=fieldValue('lat'),b=fieldValue('lon')
 if(Boolean(a)!==Boolean(b)||Math.abs(Number(a))>90||Math.abs(Number(b))>180)throw Error('请填入一对有效的经纬度，或将两格同时留空。')
 if(!sub||!sc||((sub==='no_odor')!==(sc==='0')))throw Error('未闻到气味时强度需为 0，其他情况请选 1 至 6。')
 const hour=Number(when.slice(11,13)),daypart=hour<5?'night':hour<12?'morning':hour<18?'afternoon':hour<21?'evening':'night'
 const uid=Array.from(crypto.getRandomValues(new Uint8Array(12)),b=>b.toString(16).padStart(2,'0')).join('')
 return {record_id:'field_'+uid,source_id:'field_local',observation_type:'field_observation',country:cc,city,
  location_basis:a?'field_grid':'field_city',latitude:a?Number(a).toFixed(3):'',longitude:b?Number(b).toFixed(3):'',grid_degrees:a?'0.001':'',
  place_type:fieldValue('place'),record_date:when.slice(0,10),record_time:when.slice(11),date_basis:'field_observed',record_precision:'minute',
  timezone:'UTC'+off,recorded_at_utc:d.toISOString().replace('.000Z','Z'),year:Number(when.slice(0,4)),month:Number(when.slice(5,7)),day:Number(when.slice(8,10)),hour,
  time_of_day:daypart,time_precision:'minute',odor_status:sc==='0'?'explicit_absence':'reported',odor_category:tax[sub][0],odor_subcategory:sub,
  intensity:Number(sc),intensity_scale:'field_0_6',intensity_label:$('score').selectedOptions[0].text.slice(2),
  pleasantness:sc==='0'?'':fieldValue('mood'),duration:fieldValue('duration'),source_location:sc==='0'?'':fieldValue('source'),perception_location:fieldValue('perception'),extraction_rule:'field_entry',quality_flags:a?'':'no_coordinates'}
}
function preview(){
 $('save').disabled=$('undo').disabled=!rows.length
 $('n').textContent=rows.length
 const table=document.createElement('table')
 const line=(arr,tag)=>{const tr=table.insertRow();for(let v of arr){const cell=document.createElement(tag);cell.textContent=v;tr.append(cell)}}
 line(['当地时间','城市','气味','强度'],'th')
 for(const r of rows.slice(-10).reverse())line([r.record_date+' '+r.record_time,r.city,tax[r.odor_subcategory][1],r.intensity],'td')
 $('snap').replaceChildren(...(rows.length?[table]:[]))
}
function serialize(){
 const q=v=>'"'+String(v??'').replaceAll('"','""')+'"'
 return '\ufeff'+fields.join(',')+'\r\n'+rows.map(r=>fields.map(k=>q(r[k])).join(',')).join('\r\n')+'\r\n'
}
$('form').onsubmit=e=>{
 e.preventDefault()
 try{rows.push(record());preview();$('status').textContent='已加入。关闭页面前请导出。'
  for(let key of ['odor','score','mood','source','duration'])$(key).value=''
  $('when').value=''
 }catch(err){$('status').textContent=err.message}
}
$('now').onclick=now
$('undo').onclick=()=>{if(rows.length&&confirm('撤回刚才加入的一条记录？')){rows.pop();preview();$('status').textContent='已撤回。'}}
$('save').onclick=()=>{
 if(!rows.length)return
 const url=URL.createObjectURL(new Blob([serialize()],{type:'text/csv;charset=utf-8'}))
 const a=document.createElement('a');a.href=url;a.download='smell_field_'+new Date().toISOString().replace(/\D/g,'').slice(0,14)+'.csv';document.body.append(a);a.click();a.remove()
 setTimeout(()=>URL.revokeObjectURL(url),1000);$('status').textContent='已请求导出，请确认文件下载成功。'
}
now()
</script></body></html>'''
def make():
 target=OUT/'field';target.mkdir(exist_ok=True)
 s=HTML
 for k,v in {'FIELDS':F,'CODES':dict(sorted((x.alpha_2,x.name)for x in pycountry.countries)),'TAX':TAX}.items():s=s.replace('@@'+k+'@@',json.dumps(v,ensure_ascii=False))
 (target/'field_log.html').write_text(s,encoding='utf8')
 ctocsv(target/'blank_template.csv',[],F)
if __name__=='__main__':make()

