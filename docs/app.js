fetch('data/summary.json').then(r=>r.json()).then(D=>{
const $=K.$,usd=v=>'$'+K.fmt(v),M=D.model;
const LB={Contract:['العقد','Contract'],InternetService:['الإنترنت','Internet'],PaymentMethod:['الدفع','Payment'],TechSupport:['دعم فني','Tech support'],OnlineSecurity:['أمان أونلاين','Online security'],PaperlessBilling:['فاتورة إلكترونية','Paperless billing'],SeniorCitizen:['كبار السن','Senior citizen'],Dependents:['معالين','Dependents'],Partner:['شريك','Partner'],tenure_band:['مدة الاشتراك (شهور)','Tenure (months)'],charge_band:['الفاتورة الشهرية $','Monthly charge $'],StreamingTV:['بث تلفزيوني','Streaming TV'],StreamingMovies:['بث أفلام','Streaming movies']};
const lab=c=>K.lang==='ar'?LB[c][0]:LB[c][1];
const st={eda:K.store.get('eda','Contract')};
function ov(){
 const k=$('#k-ov');k.innerHTML='';
 [[{ar:'عملاء',en:'Customers'},K.fmt(D.n)],[{ar:'نسبة الانسحاب',en:'Churn rate'},K.pct(D.churn_rate),K.fmt(D.churned)+(K.lang==='ar'?' عميل':' customers')],[{ar:'إيراد شهري ضايع',en:'Monthly revenue lost'},usd(D.revenue_lost_per_month)],[{ar:'متوسط فاتورة المنسحب',en:'Avg bill, churned'},usd(D.monthly_charge_churned),(K.lang==='ar'?'اللي فاضل: ':'stayed: ')+usd(D.monthly_charge_stayed)]].forEach(a=>k.append(K.kpi(a[0],a[1],a[2])));
 const f=$('#f-ov');f.innerHTML='';f.append(K.select(Object.keys(D.eda).map(c=>[c,lab(c)]),st.eda,v=>{st.eda=v;K.store.set('eda',v);ov()}));
 const rows=D.eda[st.eda];$('#t-eda').textContent=(K.lang==='ar'?'نسبة الانسحاب حسب ':'Churn rate by ')+lab(st.eda);
 K.bars($('#c-eda'),rows.map(r=>({label:r.k+' ('+K.fmt(r.n)+')',value:r.rate,color:r.rate>D.churn_rate?'#dc2626':'#0d9488'})),{fmt:v=>K.pct(v)});
 $('#n-eda').textContent=(K.lang==='ar'?'الأحمر أعلى من المتوسط العام ':'Red is above the overall average ')+K.pct(D.churn_rate)+'.';
 const c=Object.fromEntries(D.eda.Contract.map(r=>[r.k,r])),t=D.eda.tenure_band[0],i=Object.fromEntries(D.eda.InternetService.map(r=>[r.k,r]));
 $('#insight').textContent=K.lang==='ar'?`العقد الشهري بينسحب منه ${K.pct(c['Month-to-month'].rate)} مقابل ${K.pct(c['Two year'].rate)} للعقد سنتين. أول 6 شهور هي الأخطر: ${K.pct(t.rate)}. الألياف الضوئية ${K.pct(i['Fiber optic'].rate)} مقابل DSL ${K.pct(i['DSL'].rate)}.`:`Month-to-month customers churn at ${K.pct(c['Month-to-month'].rate)} against ${K.pct(c['Two year'].rate)} on two-year contracts. The first 6 months are the riskiest: ${K.pct(t.rate)}. Fibre optic churns at ${K.pct(i['Fiber optic'].rate)} against DSL ${K.pct(i['DSL'].rate)}.`;
}
function md(){
 const L=D.models['Logistic regression'],k=$('#k-md');k.innerHTML='';
 [['AUC',L.auc.toFixed(3),{ar:'قدرة الترتيب (1 = مثالي)',en:'ranking power (1 = perfect)'}],[{ar:'دقة',en:'Accuracy'},K.pct(L.accuracy),(K.lang==='ar'?'التخمين الأعمى: ':'majority guess: ')+K.pct(D.baseline_accuracy)],[{ar:'Recall',en:'Recall'},K.pct(L.recall),{ar:'من المنسحبين الفعليين اتمسك كام',en:'of real churners caught'}],[{ar:'Precision',en:'Precision'},K.pct(L.precision),{ar:'من المتنبَّأ بيهم فعلا انسحبوا',en:'of flagged who really left'}]].forEach(a=>k.append(K.kpi(typeof a[0]==='string'?{ar:a[0],en:a[0]}:a[0],a[1],a[2])));
 const rows=Object.entries(D.models).map(([n,m])=>Object.assign({name:n},m));
 K.table($('#t-models'),[{h:{ar:'النموذج',en:'Model'},k:'name'},{h:'AUC',k:'auc',n:1,f:v=>v.toFixed(3)},{h:{ar:'دقة',en:'Accuracy'},k:'accuracy',n:1,f:v=>K.pct(v)},{h:'Precision',k:'precision',n:1,f:v=>K.pct(v)},{h:'Recall',k:'recall',n:1,f:v=>K.pct(v)},{h:'F1',k:'f1',n:1,f:v=>v.toFixed(3)}],rows,{search:false,file:'models.csv'});
 K.line($('#c-roc'),D.roc.map(r=>r[0].toFixed(2)),[{name:'ROC',data:D.roc.map(r=>r[1]),color:'#1e40af'},{name:{ar:'تخمين عشوائي',en:'random'},data:D.roc.map(r=>r[0]),color:'#94a3b8'}],{fmt:v=>v.toFixed(1),full:v=>v.toFixed(3),h:240});
 const top=[...M.features].sort((a,b)=>Math.abs(b.std_w)-Math.abs(a.std_w)).slice(0,10);
 K.bars($('#c-drv'),top.map(f=>({label:f.name,value:f.std_w,color:f.std_w>0?'#dc2626':'#1e40af'})),{fmt:v=>v.toFixed(2)});
}
// predictor
const cur=K.store.get('cust',{tenure:12,MonthlyCharges:70,Contract:'Month-to-month',InternetService:'Fiber optic',PaymentMethod:'Electronic check',OnlineSecurity:'No',TechSupport:'No',PaperlessBilling:'Yes',SeniorCitizen:'No',Partner:'No',Dependents:'No',StreamingTV:'No',StreamingMovies:'No'});
const sig=z=>1/(1+Math.exp(-z));
function score(c){let z=M.intercept;const parts=[];M.features.forEach(f=>{const x=f.level===null?+c[f.col]:(c[f.col]===f.level?1:0);const v=f.w*(x-f.mu);z+=f.w*x;parts.push({n:f.name,v})});return{p:sig(z),parts}}
function pr(){
 const f=$('#f-pr');if(!f.children.length){
  const mk=(lbl,el)=>{const d=K.el('label',{style:'display:block;min-width:46%;flex:1'},[K.el('div',{class:'note'},[lbl]),el]);f.append(d)};
  const rg=(key,min,max)=>{const inp=K.el('input',{type:'range',min,max,value:cur[key]});const o=K.el('span',{class:'note'},[String(cur[key])]);inp.addEventListener('input',()=>{cur[key]=+inp.value;o.textContent=inp.value;K.store.set('cust',cur);pr()});return K.el('div',{},[inp,o])};
  mk(K.el('span',{'data-ar':'مدة الاشتراك (شهور)','data-en':'Tenure (months)'}),rg('tenure',0,72));
  mk(K.el('span',{'data-ar':'الفاتورة الشهرية $','data-en':'Monthly charge $'}),rg('MonthlyCharges',18,120));
  M.cat.forEach(c=>{const s=K.el('select');M.levels[c].forEach(l=>s.append(K.el('option',{value:l},[l])));s.value=cur[c];s.addEventListener('change',()=>{cur[c]=s.value;K.store.set('cust',cur);pr()});mk(K.el('span',{'data-ar':LB[c]?LB[c][0]:c,'data-en':LB[c]?LB[c][1]:c}),s)});
  K.i18n()}
 const r=score(cur),p=r.p;const risk=p>=.5?['r',{ar:'خطر عالي',en:'High risk'}]:p>=.25?['y',{ar:'خطر متوسط',en:'Medium risk'}]:['g',{ar:'خطر منخفض',en:'Low risk'}];
 $('#o-pr').innerHTML=`<div style="font-size:38px;font-weight:800;color:var(--pri)">${K.pct(p,1)}</div><span class="tag ${risk[0]}">${K.t(risk[1])}</span><div class="note" style="margin-top:6px">${K.lang==='ar'?'متوسط الانسحاب في الداتا '+K.pct(D.churn_rate):'Average churn in the data: '+K.pct(D.churn_rate)}</div>`;
 const top=r.parts.sort((a,b)=>Math.abs(b.v)-Math.abs(a.v)).slice(0,7);
 K.bars($('#c-pr'),top.map(x=>({label:x.n,value:x.v,color:x.v>0?'#dc2626':'#1e40af'})),{fmt:v=>(v>0?'+':'')+v.toFixed(2)});
 sav();
}
const saved=K.store.get('saved',[]);
function sav(){K.table($('#t-sav'),[{h:{ar:'#',en:'#'},k:'i',n:1},{h:{ar:'العقد',en:'Contract'},k:'Contract'},{h:{ar:'شهور',en:'Months'},k:'tenure',n:1},{h:{ar:'فاتورة',en:'Bill'},k:'MonthlyCharges',n:1},{h:{ar:'احتمال',en:'Prob.'},k:'p',n:1,f:v=>K.pct(v,1)}],saved,{search:false,pageSize:6,file:'saved-scenarios.csv'})}
$('#save').onclick=()=>{saved.push(Object.assign({i:saved.length+1,p:score(cur).p},cur));K.store.set('saved',saved);sav()};
$('#clear').onclick=()=>{saved.length=0;K.store.set('saved',saved);sav()};
// campaign
const cp0=K.store.get('cp',{t:0.5,cost:20,succ:30,months:12});
function cp(){
 const f=$('#f-cp');if(!f.children.length){
  const row=(lbl,key,min,max,step)=>{const inp=K.el('input',{type:'range',min,max,step,value:cp0[key]});const o=K.el('b',{},[String(cp0[key])]);inp.addEventListener('input',()=>{cp0[key]=+inp.value;o.textContent=inp.value;K.store.set('cp',cp0);cp()});f.append(K.el('div',{style:'margin-bottom:8px'},[K.el('div',{class:'note'},[lbl,' : ',o]),inp]))};
  row(K.el('span',{'data-ar':'الحد (احتمال الانسحاب)','data-en':'Threshold (churn probability)'}),'t',0.05,0.95,0.01);
  row(K.el('span',{'data-ar':'تكلفة العرض لكل عميل $ (افتراض)','data-en':'Offer cost per customer $ (assumption)'}),'cost',0,100,1);
  row(K.el('span',{'data-ar':'نسبة نجاح العرض % (افتراض)','data-en':'Offer success rate % (assumption)'}),'succ',5,80,1);
  row(K.el('span',{'data-ar':'شهور احتفاظ إضافية (افتراض)','data-en':'Extra months kept (assumption)'}),'months',3,36,1);K.i18n()}
 const calc=t=>{let fl=0,tp=0,fn=0,gain=0;D.test.forEach(([p,y,mc])=>{if(p>=t){fl++;if(y){tp++;gain+=cp0.succ/100*mc*cp0.months}}else if(y)fn++});return{fl,tp,fn,net:gain-fl*cp0.cost,gain}};
 const r=calc(cp0.t),k=$('#k-cp');k.innerHTML='';
 [[{ar:'عملاء هيتبعتلهم',en:'Customers contacted'},K.fmt(r.fl)],[{ar:'منسحبين فعليين اتمسكوا',en:'Real churners reached'},K.fmt(r.tp),K.pct(r.tp/(r.tp+r.fn||1),0)+(K.lang==='ar'?' من كل المنسحبين':' of all churners')],[{ar:'إيراد محفوظ',en:'Revenue kept'},usd(r.gain)],[{ar:'صافي الربح',en:'Net benefit'},usd(r.net),(K.lang==='ar'?'بعد تكلفة ':'after ')+usd(r.fl*cp0.cost)]].forEach(a=>k.append(K.kpi(a[0],a[1],a[2])));
 const ts=[...Array(19)].map((_,i)=>.05+i*.05),nets=ts.map(t=>calc(t).net);const best=ts[nets.indexOf(Math.max(...nets))];
 K.cols($('#c-cp'),ts.map(t=>t.toFixed(2)),[{name:{ar:'صافي الربح',en:'Net benefit'},data:nets}],{fmt:v=>'$'+K.short(v),full:usd,colorFn:(v,i)=>Math.abs(ts[i]-best)<.001?'#0d9488':(v<0?'#dc2626':'#1e40af')});
 $('#c-cp').append(K.el('div',{class:'note'},[(K.lang==='ar'?'أفضل حد بالافتراضات دي: ':'Best threshold under these assumptions: ')+best.toFixed(2)]));
}
let tb;
function cu(){
 const f=$('#f-cu');f.innerHTML='';const sel=K.select([['all',{ar:'كل العملاء',en:'All customers'}],['test',{ar:'عملاء الاختبار فقط (النموذج لم يرهم)',en:'Held-out test customers only (unseen by the model)'}]],K.store.get('cus','test'),v=>{K.store.set('cus',v);cu()});f.append(sel);
 const rows=D.customers.filter(r=>sel.value==='all'||r[6]===1).map(r=>({id:r[0],tenure:r[1],contract:r[2],mc:r[3],p:r[4],y:r[5]}));
 K.table($('#t-cu'),[{h:{ar:'العميل',en:'Customer'},k:'id'},{h:{ar:'احتمال الانسحاب',en:'Churn prob.'},k:'p',n:1,f:v=>K.pct(v,1)},{h:{ar:'العقد',en:'Contract'},k:'contract'},{h:{ar:'شهور',en:'Months'},k:'tenure',n:1},{h:{ar:'فاتورة $',en:'Bill $'},k:'mc',n:1},{h:{ar:'النتيجة الفعلية',en:'Actual'},v:r=>r.y?'Churned':'Stayed',html:r=>`<span class="tag ${r.y?'r':'g'}">${r.y?(K.lang==='ar'?'انسحب':'Churned'):(K.lang==='ar'?'استمر':'Stayed')}</span>`}],rows,{sort:1,file:'customers-risk.csv'});
}
$('#sub').textContent=K.lang==='ar'?'':'';
const sub=()=>$('#sub').textContent=K.lang==='ar'?`${K.fmt(D.n)} عميل حقيقي (بيانات IBM). نموذج انحدار لوجستي AUC ${D.models['Logistic regression'].auc.toFixed(2)} على ${K.fmt(D.test_size)} عميل لم يرهم النموذج.`:`${K.fmt(D.n)} real customers (IBM sample data). Logistic regression, AUC ${D.models['Logistic regression'].auc.toFixed(2)} on ${K.fmt(D.test_size)} customers the model never saw.`;
$('#foot').innerHTML=`<span data-ar="البيانات: IBM Telco Customer Churn (7,043 عميل) من مستودع IBM على GitHub. التقسيم 80/20 مع ثبات النسبة، seed 42. الكود مفتوح." data-en="Data: IBM Telco Customer Churn (7,043 customers), IBM's GitHub repository. 80/20 stratified split, seed 42. Open code."></span> <a href="https://github.com/IBM/telco-customer-churn-on-icp4d">source</a>`;
$('#lang').onclick=()=>K.setLang(K.lang==='ar'?'en':'ar');
const all=()=>{K.i18n();$('#lang').textContent=K.lang==='ar'?'English':'العربية';sub();ov();md();pr();cp();cu()};
K.onLang(()=>{$('#f-pr').innerHTML='';$('#f-cp').innerHTML='';all()});all();K.tabs();
});
