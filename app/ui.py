PAGE = "<!doctype html>\n<html lang=\"ar\" dir=\"rtl\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n<link rel=\"icon\" href=\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230f766e'/%3E%3Ctext x='16' y='22' font-size='17' font-family='Arial' font-weight='700' text-anchor='middle' fill='white'%3EM%3C/text%3E%3C/svg%3E\">\n<title>تحليل انسحاب العملاء: Telco</title>\n<style>\n*{box-sizing:border-box}\nbody{font-family:Tahoma,'Segoe UI',Arial,sans-serif;direction:rtl;margin:0;background:#f4f6f8;color:#1c2733}\nheader{background:#7a2e8e;color:#fff;padding:18px 16px}\nheader h1{margin:0 0 6px;font-size:20px}\nheader p{margin:0;font-size:13px;opacity:.92}\nmain{max-width:960px;margin:0 auto;padding:14px}\n#tables{overflow-x:auto}\n.row{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;align-items:center}\nselect,input,button,a.dl{font-family:inherit;font-size:13px;padding:8px 10px;border:1px solid #ccd5dd;border-radius:8px;background:#fff;color:#1c2733}\na.dl{display:inline-block;text-decoration:none;border-color:#7a2e8e;color:#7a2e8e;font-weight:700}\na.dl:hover{background:#7a2e8e;color:#fff}\n.kpis{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin-bottom:14px}\n.kpi{background:#fff;border:1px solid #e2e8ee;border-radius:10px;padding:12px}\n.kpi b{display:block;font-size:19px;margin-bottom:4px}\n.kpi span{font-size:12px;color:#5b6b7b}\ntable{display:table;width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;margin-bottom:14px;font-size:13px}\nth,td{padding:8px 10px;border-bottom:1px solid #eef1f4;text-align:right}\nth{background:#eef3f6;font-size:12px;color:#41505f}\nh2{font-size:16px;margin:18px 0 8px}\nfooter{max-width:960px;margin:0 auto;padding:14px;font-size:12px;color:#5b6b7b}\n</style>\n</head>\n<body>\n<header><h1>تحليل انسحاب العملاء: Telco</h1><p>من يغادر ولماذا، وماذا تربح حملة احتفاظ، محسوبا على عملاء لم يرهم النموذج.</p></header>\n<main>\n<div class=\"row\" id=\"controls\"><label>حد التواصل</label><input id=\"thr\" type=\"number\" value=\"0.5\" step=\"0.05\" min=\"0.05\" max=\"0.95\" style=\"width:80px\"><label>تكلفة العرض (افتراض)</label><input id=\"cost\" type=\"number\" value=\"20\" style=\"width:70px\"><label>نجاح العرض % (افتراض)</label><input id=\"succ\" type=\"number\" value=\"30\" style=\"width:70px\"></div>\n<div class=\"kpis\" id=\"kpis\"><div class=\"kpi\"><b>…</b><span>جارٍ التحميل</span></div></div>\n<div id=\"tables\"><p style=\"padding:12px;opacity:.75\">جارٍ تحميل الجداول…</p></div>\n<div class=\"row\" id=\"dls\"></div>\n</main>\n<footer>البيانات: IBM Telco Customer Churn — 7,043 عميلا، 1,869 منسحبا (26.5%). نموذج انحدار لوجستي، النتائج على 1,409 عميلا لم يرهم النموذج. تكلفة العرض ونسبة النجاح وعدد الأشهر افتراضات قابلة للتعديل وليست بيانات الشركة. النموذج: <a href='/api/summary'>/api/summary</a> · تنبؤ لعميل: <a href='/docs#/default/predict_api_predict_get'>/api/predict</a></footer>\n<script>\nconst CFG = {\"url\": function(){var u='/api/campaign?threshold='+document.getElementById('thr').value+'&cost='+document.getElementById('cost').value+'&success='+document.getElementById('succ').value;return u;}, \"kpis\": [{\"key\": \"contacted\", \"label\": \"عملاء يتم التواصل معهم\", \"fmt\": \"num\", \"value\": function(d){return d.contacted;}}, {\"key\": \"reached\", \"label\": \"منسحبون فعليون تم الوصول إليهم\", \"fmt\": \"num\", \"value\": function(d){return d.churners_reached;}}, {\"key\": \"kept\", \"label\": \"إيراد محفوظ $\", \"fmt\": \"money\", \"value\": function(d){return d.revenue_kept;}}, {\"key\": \"net\", \"label\": \"صافي الربح $\", \"fmt\": \"money\", \"value\": function(d){return d.net;}}, {\"key\": \"best\", \"label\": \"أفضل حد بهذه الافتراضات\", \"fmt\": \"\", \"value\": function(d){return d.best_threshold;}}], \"tables\": [], \"downloads\": [{\"label\": \"تنزيل قائمة المخاطر (CSV)\", \"href\": function(){return '/api/customers.csv';}}, {\"label\": \"تنزيل تحليل الحملة (CSV)\", \"href\": function(){return '/api/campaign.csv?cost='+document.getElementById('cost').value+'&success='+document.getElementById('succ').value;}}], \"bind\": function(load){load();['thr','cost','succ'].forEach(function(i){document.getElementById(i).addEventListener('change',load);});}};\n\nfunction fmt(v, f){\n  if(v==null) return \"-\";\n  if(f===\"money\") return Number(v).toLocaleString(\"en-US\",{minimumFractionDigits:2,maximumFractionDigits:2});\n  if(f===\"pct\") return (Number(v)*100).toFixed(1)+\"%\";\n  if(f===\"num\") return Number(v).toLocaleString(\"en-US\");\n  return v;\n}\nasync function load(){\n  let d;\n  try { d = await (await fetch(CFG.url())).json(); }\n  catch (e) {\n    document.getElementById(\"kpis\").innerHTML = '<div class=\"kpi\"><b>!</b><span>تعذر تحميل البيانات</span></div>';\n    document.getElementById(\"tables\").innerHTML = '<p style=\"padding:12px\">تعذر تحميل الجداول، جرّب تحديث الصفحة.</p>';\n    return;\n  }\n  const k = document.getElementById(\"kpis\"); k.innerHTML=\"\";\n  CFG.kpis.forEach(function(def){\n    const el=document.createElement(\"div\"); el.className=\"kpi\";\n    el.innerHTML=\"<b>\"+fmt(def.value?def.value(d):d[def.key],def.fmt)+\"</b><span>\"+def.label+\"</span>\";\n    k.appendChild(el);\n  });\n  const t = document.getElementById(\"tables\"); t.innerHTML=\"\";\n  CFG.tables.forEach(function(def){\n    const h=document.createElement(\"h2\"); h.textContent=def.title; t.appendChild(h);\n    const rows=(def.rows(d)||[]).slice(0,def.limit||10);\n    const tb=document.createElement(\"table\");\n    let html=\"<tr>\"+def.cols.map(function(c){return \"<th>\"+c.label+\"</th>\";}).join(\"\")+\"</tr>\";\n    rows.forEach(function(r){\n      html+=\"<tr>\"+def.cols.map(function(c){return \"<td>\"+fmt(def.val?def.val(r,c.k):r[c.k],c.fmt)+\"</td>\";}).join(\"\")+\"</tr>\";\n    });\n    tb.innerHTML=html; t.appendChild(tb);\n  });\n  const dl=document.getElementById(\"dls\"); dl.innerHTML=\"\";\n  CFG.downloads.forEach(function(def){\n    const a=document.createElement(\"a\"); a.className=\"dl\"; a.textContent=def.label; a.href=def.href(); dl.appendChild(a);\n  });\n}\ndocument.addEventListener(\"DOMContentLoaded\", function(){\n  (CFG.bind||function(){})(load);\n  if(!(CFG.bind)) load();\n});\n\n</script>\n</body>\n</html>"

_NCSS = """<style>
.nlist{display:flex;flex-direction:column;gap:8px;margin-top:10px}
.nitem{background:#fff;border:1px solid #e3e8ee;border-radius:8px;padding:8px 10px;cursor:pointer}
.nitem:hover{border-color:#1d4f91}
.nmeta{display:flex;justify-content:space-between;gap:8px;font-size:12px;color:#5b6b7b;margin-bottom:4px}
.nbody{font-size:13px;line-height:1.5;overflow-wrap:anywhere}
.nempty{font-size:12px;color:#5b6b7b;margin:8px 0 0}
</style>"""

_NHTML = """<section id="scenarios"><h2>\u0633\u064a\u0646\u0627\u0631\u064a\u0648\u0647\u0627\u062a \u0645\u062d\u0641\u0648\u0638\u0629</h2>
<p style="font-size:12px;color:#5b6b7b;margin:0 0 8px">\u0627\u0636\u0628\u0637 \u0627\u0644\u0645\u0624\u0634\u0631\u0627\u062a \u0623\u0639\u0644\u0627\u0647 \u062b\u0645 \u0627\u062d\u0641\u0638 \u0627\u0644\u0633\u064a\u0646\u0627\u0631\u064a\u0648 \u0628\u0627\u0633\u0645. \u064a\u064f\u062d\u0641\u0638 \u0641\u064a \u0642\u0627\u0639\u062f\u0629 \u0628\u064a\u0627\u0646\u0627\u062a Postgres \u0648\u064a\u0631\u0627\u0647 \u0643\u0644 \u0632\u0627\u0626\u0631. \u0627\u0636\u063a\u0637 \u0639\u0644\u0649 \u0633\u064a\u0646\u0627\u0631\u064a\u0648 \u0645\u062d\u0641\u0648\u0638 \u0644\u062a\u0639\u064a\u064a\u062f \u0642\u064a\u0645\u062a\u0647 \u0641\u064a \u0627\u0644\u0645\u0624\u0634\u0631\u0627\u062a.</p>
<div class="row"><input id="sname" maxlength="60" placeholder="\u0627\u0633\u0645 \u0627\u0644\u0633\u064a\u0646\u0627\u0631\u064a\u0648" style="flex:1;min-width:160px"><button id="ssave">\u062d\u0641\u0638 \u0627\u0644\u0633\u064a\u0646\u0627\u0631\u064a\u0648</button></div>
<div id="smsg" style="font-size:12px;color:#b3352b"></div>
<div id="slist" class="nlist"></div></section>"""

_NJS = """(function(){
function esc(s){return String(s).replace(/[&<>]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;"}[c];});}
function money(n){return "$"+Number(n).toLocaleString("en-US",{maximumFractionDigits:0});}
function setv(id,v){var el=document.getElementById(id);if(!el)return;el.value=v;el.dispatchEvent(new Event("input",{bubbles:true}));}
function show(){
  fetch("/api/scenarios").then(function(r){return r.json();}).then(function(d){
    var ns=d.scenarios||[];var t=document.getElementById("slist");
    if(!ns.length){t.innerHTML='<p class="nempty">\u0644\u0627 \u0633\u064a\u0646\u0627\u0631\u064a\u0648\u0647\u0627\u062a \u0645\u062d\u0641\u0648\u0638\u0629 \u0628\u0639\u062f.</p>';return;}
    var h="";
    ns.forEach(function(x){
      h+='<div class="nitem" data-thr="'+esc(x.threshold)+'" data-cost="'+esc(x.offer_cost)+'" data-succ="'+esc(x.success_pct)+'"><div class="nmeta"><span>'+esc(x.name)+'</span><span>'+esc((x.created_at||"").slice(0,10))+'</span></div><div class="nbody">\u0639\u062a\u0628\u0629 '+Math.round(x.threshold*100)+'% \u00b7 \u062a\u0643\u0644\u0641\u0629 \u0627\u0644\u0639\u0631\u0636 '+money(x.offer_cost)+' \u00b7 \u0646\u062c\u0627\u062d '+x.success_pct+'% \u00b7 \u0635\u0627\u0641\u064a '+money(x.net)+' \u00b7 \u062a\u0648\u0627\u0635\u0644 '+x.contacted+'</div></div>';
    });
    t.innerHTML=h;
    Array.prototype.forEach.call(t.querySelectorAll(".nitem"),function(el){
      el.addEventListener("click",function(){
        setv("thr",el.getAttribute("data-thr"));setv("cost",el.getAttribute("data-cost"));setv("succ",el.getAttribute("data-succ"));
        if(typeof load==="function"){load();}
        window.scrollTo({top:0,behavior:"smooth"});
      });
    });
  }).catch(function(){});
}
document.addEventListener("DOMContentLoaded",function(){
  show();
  document.getElementById("ssave").addEventListener("click",function(){
    var msg=document.getElementById("smsg");msg.textContent="";
    var body={name:document.getElementById("sname").value,threshold:Number(document.getElementById("thr").value),cost:Number(document.getElementById("cost").value),success:Number(document.getElementById("succ").value),months:12};
    fetch("/api/scenarios",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}).then(function(r){
      if(!r.ok){return r.json().then(function(e){throw new Error(e.detail||"error");});}
      document.getElementById("sname").value="";show();
    }).catch(function(e){msg.textContent="\u062a\u0639\u0630\u0631 \u0627\u0644\u062d\u0641\u0638: "+e.message;});
  });
});
})();"""

PAGE = PAGE.replace('<div class="row" id="dls"></div>', '<div class="row" id="dls"></div>' + _NHTML + _NCSS, 1)
PAGE = PAGE.replace('</script>', _NJS + '</script>', 1)


# In-app changelog badge shown in the running product.
UPGRADE_BADGE = r'''<style id="upgrade-badge-pad">body{padding-bottom:56px}</style><script id="upgrade-badge">(function(){
if (window.__upgradeBadgeLoaded) return; window.__upgradeBadgeLoaded = true;
var CFG = {"title": "What changed in this app", "sub": "Upgraded on four axes. Everything below is running in the app you are looking at.", "tests": "9 → 17", "axes": [{"title": "Error handling", "points": ["Every response carries X-Request-ID and X-Response-Time-ms.", "An unhandled error returns a fixed JSON body with the request id, not an HTML traceback page."]}, {"title": "Permissions and security", "points": ["Security headers on every response: nosniff, frame-deny, referrer-policy, HSTS.", "Saving a scenario is limited to 20 per hour per client; the 21st answers 429."]}, {"title": "Performance with larger data", "points": ["Responses are gzipped.", "?section= returns one part of the summary instead of the whole payload."]}, {"title": "Reliable tests", "points": ["The suite grew from 9 to 17: the API contract, the section 400, the 429 on the scenario limit, the headers and the error shape."]}], "meta": "Checked on the live URL after the deploy."};
var host = document.createElement('div');
host.setAttribute('data-upgrade-badge','1');
host.style.cssText = 'position:fixed;z-index:2147483000;inset-inline-start:12px;bottom:12px;';
var root = host.attachShadow({mode:'open'});
var css = ''
+'*{box-sizing:border-box;font-family:inherit}'
+'.pill{display:inline-flex;align-items:center;gap:6px;background:#0f766e;color:#fff;border:0;border-radius:999px;padding:7px 12px;font:600 12px/1 "Segoe UI",Tahoma,Arial,sans-serif;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.18);opacity:.92}'
+'.pill:hover,.pill:focus-visible{opacity:1;outline:2px solid #fff;outline-offset:2px}'
+'.pill .dot{width:6px;height:6px;border-radius:50%;background:#5eead4}'
+'.wrap{position:fixed;inset:0;background:rgba(10,20,25,.45);display:none}'
+'.wrap[data-open="1"]{display:block}'
+'.panel{position:fixed;inset-inline:0;bottom:0;max-height:78vh;overflow:auto;background:#fff;color:#14232b;border-radius:14px 14px 0 0;padding:16px 16px calc(16px + env(safe-area-inset-bottom));box-shadow:0 -6px 30px rgba(0,0,0,.25);font:14px/1.6 "Segoe UI",Tahoma,Arial,sans-serif;direction:ltr;text-align:left}'
+'.panel h4{margin:0 0 2px;font-size:15px}'
+'.panel .sub{color:#52636d;font-size:12px;margin:0 0 10px}'
+'.panel .axis{border-top:1px solid #e6edf1;padding:9px 0 4px}'
+'.panel .axis b{display:block;font-size:13px;color:#0f766e;margin-bottom:2px}'
+'.panel ul{margin:2px 0 0;padding-inline-start:18px;font-size:12.5px;color:#243642}'
+'.panel li{margin:2px 0}'
+'.panel .close{position:absolute;inset-inline-end:12px;top:12px;background:#eef3f6;border:0;border-radius:8px;width:30px;height:30px;font-size:16px;line-height:1;cursor:pointer;color:#14232b}'
+'.panel .meta{margin-top:10px;font-size:11.5px;color:#52636d}'
+'@media(min-width:640px){.panel{inset-inline:auto;inset-inline-start:50%;transform:translateX(-50%);width:min(560px,92vw);border-radius:14px;bottom:16px}}';
var style = document.createElement('style'); style.textContent = css;
var btn = document.createElement('button');
btn.className='pill'; btn.type='button';
btn.setAttribute('aria-haspopup','dialog');
btn.innerHTML = '<span class="dot"></span>v2 &middot; <span data-tests>'+CFG.tests+' tests</span> &middot; what changed';
// The count in this badge is a claim like any other: replace it with the number CI measured for
// this deployment instead of leaving it frozen at the day it was written.
fetch('/status.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (d) {
  var t = (d.tests && d.tests.total) || (d.ci && d.ci.tests && d.ci.tests.total);
  if (!t) return;
  var el = root.querySelector('[data-tests]');
  if (el) el.textContent = t + ' tests';
}).catch(function () {});
var wrap = document.createElement('div'); wrap.className='wrap';
var panel = document.createElement('div'); panel.className='panel'; panel.setAttribute('role','dialog'); panel.setAttribute('aria-modal','true');
var axes = CFG.axes.map(function(a){ return '<div class="axis"><b>'+a.title+'</b><ul>'+a.points.map(function(p){return '<li>'+p+'</li>';}).join('')+'</ul></div>'; }).join('');
panel.innerHTML = '<button class="close" aria-label="Close">&times;</button><h4>'+CFG.title+'</h4><p class="sub">'+CFG.sub+'</p>'+axes+'<p class="meta">'+CFG.meta+'</p>';
wrap.appendChild(panel); root.appendChild(style); root.appendChild(btn); root.appendChild(wrap);
function open(){ wrap.setAttribute('data-open','1'); panel.querySelector('.close').focus(); }
function close(){ wrap.removeAttribute('data-open'); btn.focus(); }
btn.addEventListener('click', open);
panel.querySelector('.close').addEventListener('click', close);
wrap.addEventListener('click', function(e){ if (e.target === wrap) close(); });
document.addEventListener('keydown', function(e){ if (e.key === 'Escape' && wrap.getAttribute('data-open') === '1') close(); });
(document.body || document.documentElement).appendChild(host);
})();</script>'''
PAGE = PAGE.replace('</body>', UPGRADE_BADGE + '</body>')

# The footer badge: tests and coverage read from this app's own status file at load, hidden when
# the file is missing. No version number is printed.
FOOTER_BADGE = r"""<div id="footer-badge" hidden style="text-align:center;font-size:12px;line-height:1.5;color:#52636d;padding:16px 12px 20px;font-family:'Segoe UI',Tahoma,Arial,sans-serif"></div>
<script id="footer-badge-script">(function(){var e=document.getElementById('footer-badge');if(!e)return;
function put(s){if(!s)return false;var t=s.tests&&typeof s.tests.total==='number'?s.tests.total:null;var c=s.coverage?(s.coverage.lines!=null?s.coverage.lines:s.coverage.statements):null;if(t==null&&c==null)return false;var p=[];if(t!=null)p.push(t+' tests');if(c!=null)p.push((Math.round(c*10)/10)+'% coverage');e.textContent=p.join(' \u00b7 ');e.hidden=false;return true;}
fetch('/status.json',{cache:'no-store'}).then(function(r){if(!r.ok)throw 0;return r.json();}).then(function(s){if(put(s))return;throw 0;}).catch(function(){fetch('/api/status',{cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(s){put(s);}).catch(function(){});});})();</script>"""
PAGE = PAGE.replace('</body>', FOOTER_BADGE + '</body>', 1)
