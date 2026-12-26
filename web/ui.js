'use strict';
const $=id=>document.getElementById(id), form=$('setup'), fields=form.elements;
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const color={baseline:'#ffffff',promote:'#c8f677',keep:'#7cd5dc',reject:'#ff966e'};
const ms=m=>m?m.ms.toFixed(3)+' ms':'—', mem=m=>m?(m.peak/1024).toFixed(1)+' KiB':'—';
const tag=t=>'<span class="tag '+t.decision+'">'+t.decision+'</span>';
let s,uid='',page=-1,chosen=null,view='tree',busy=false,stamp='',health,serial=0;
async function api(url,data){
 const r=await fetch(url,data?{method:'POST',headers:{'X-Lab':document.querySelector('meta[name=token]').content,'Content-Type':'application/json'},body:JSON.stringify(data)}:{});
 const j=await r.json();if(!r.ok)throw Error(j.error||'Request blocked');return j
}
function reset(id){uid=id;chosen=null;page=-1;stamp='';$('filter').value='';serial++;refresh()}
async function refresh(){
 const id=++serial;
 try{
  const offset=uid&&uid===s?.run?.id?s.trials.length:0;
  const x=await api('/state?id='+uid+'&offset='+offset);if(id!==serial)return;
  if(x.offset)x.trials=s.trials.concat(x.trials);
  $('connection').textContent='Local session';$('notice').textContent='';
  const key=JSON.stringify([x.run,x.active,x.runs.length,x.trials.length,Object.keys(x.tasks).length]);
  if(key===stamp)return;
  if(uid&&uid!==x.run?.id){chosen=null;page=-1} s=x;uid=x.run?.id||'';render();stamp=key
 }catch(e){$('connection').textContent='Disconnected';$('notice').textContent=e.message}
}
function metric(label,big,detail){return '<div class="metric"><small>'+label+'</small><b>'+big+'</b><span>'+detail+'</span></div>'}
function render(){
 const {run:r,trials:t}=s;
 $('board').hidden=!r;$('welcome').hidden=!!r;$('new').disabled=!!s.active;
 syncTasks();if(!r)return;
 const c=r.config,h=r.hold,b=t[r.best],base=h?.[0]||t[0]?.metrics,m=h?.[1]||b?.metrics;
 $('history').innerHTML=s.runs.map(x=>'<option value="'+x.id+'">'+s.tasks[x.config.task].split('|')[0]+' · '+new Date(x.created*1000).toLocaleString()+' · '+x.status+'</option>').join('');
 $('history').value=r.id;
 $('mode').textContent=(c.models.length?'Local AI · '+c.models.length+' models':s.custom[c.task]?'Uploaded comparison':'Offline search')+'  /  '+c.rows.toLocaleString()+' rows  /  seed '+c.seed+'  /  '+(c.weight??70)+'% time · '+(100-(c.weight??70))+'% memory';
 $('title').textContent=s.tasks[c.task].split('|')[0];$('status').textContent=r.status;
 $('phase').textContent=r.phase;$('phase').style.color=/Caution|Tradeoff/.test(r.phase)||['failed','error','paused'].includes(r.status)?'#ae4014':'';$('count').textContent=t.length+' / '+c.trials+' trials';
 $('fill').style.width=(100*t.length/c.trials)+'%';
 $('pause').hidden=s.active!==uid;$('resume').hidden=!!s.active||!['paused','interrupted','error'].includes(r.status);
 $('export').href='/export?id='+uid;$('patch').href='/patch?id='+uid;$('patch').hidden=!h||!r.best;
 $('kpis').innerHTML=metric('Champion',b?'#'+b.n:'—',b?'Score '+b.score.toFixed(3)+' · lower wins':'Measuring reference')+
 metric(h?'Fresh data speed':'Search speed',m?(base.ms/m.ms).toFixed(2)+'×':'—',ms(base)+' → '+ms(m))+
 metric('Peak allocations',mem(m),m?(100*(1-m.peak/base.peak)).toFixed(1)+'% saved vs baseline':'Excludes input')+
 metric('Passed checks',t.filter(x=>x.metrics).length+' / '+t.length,t.filter(x=>!x.metrics).length+' rejected · '+Math.round(r.elapsed)+'s recorded');
 $('foot').textContent='Run '+uid+' · '+c.repeats+' repeats · '+c.minutes+' min limit · '+(h?'Fresh data passed. Compare timing and memory before adopting.':'No completed fresh-data check.')+' Peak includes traced Python allocations during a separate pass. Scores use the search dataset. A promotion needs >2% improvement in weighted score.';
 draw();race()
}
function draw(){
 const {run:r,trials:t}=s,active=chosen??r.best;
 const endPage=Math.max(0,Math.floor((t.length-1)/18)),p=page===-2?Math.floor(r.best/18):page<0?endPage:page;
 const batch=t.slice(p*18,p*18+18);
 $('tree').className=view==='tree'?'on':'';$('trend').className=view==='trend'?'on':'';
 $('chartTitle').textContent=view==='tree'?'Program lineage':'Weighted score';
 $('legend').innerHTML=Object.keys(color).map(k=>'<span><span style="color:'+color[k]+'">●</span> '+({baseline:'Baseline',promote:'Promoted',keep:'Passed',reject:'Rejected'})[k]+'</span>').join('');
 $('prev').disabled=p===0;$('next').disabled=p===endPage;$('caption').textContent='Page '+(p+1)+' / '+(endPage+1)+' · Select a node to inspect';
 let lines='',nodes='',pos={},last=null;
 const max=Math.max(1,...batch.map(x=>x.score||0))*1.1;
 for(let i=0;i<5;i++){
  const y=24+i*53;
  lines+='<path d="M34 '+y+' H686" stroke="#43605c" stroke-dasharray="2 6"/>';
  if(view==='trend')lines+='<text x="0" y="'+(y+4)+'" fill="#c6dcd7" font-size="11">'+(max*(4-i)/4).toFixed(1)+'</text>'
 }
 let side=0;
 batch.forEach((x,i)=>{
  const a=42+i*632/Math.max(batch.length-1,1),parent=pos[x.parent]||[10,130];
  const y=view==='trend'?(x.metrics?236-212*x.score/max:260):x.n===0||x.decision==='promote'?130:[26,219,72,178][side++%4];
  const from=view==='trend'?last:parent;
  if(from&&x.n&&!(view==='trend'&&!x.metrics)){
   const mid=(from[0]+a)/2;
   const path=view==='tree'?'C'+mid+' '+from[1]+' '+mid+' '+y+' '+a+' '+y:'L'+a+' '+y;
   lines+='<path d="M'+from.join(' ')+' '+path+'" fill="none" stroke="'+color[x.decision]+'" stroke-width="2" opacity="'+(x.decision==='promote'?1:.5)+'"/>'
  }
  pos[x.n]=[a,y];if(x.metrics)last=[a,y];
  nodes+='<g role="button" tabindex="0" data-n="'+x.n+'" aria-label="Trial '+x.n+' '+x.decision+'"><title>Trial '+x.n+' · '+x.decision+'</title><circle cx="'+a+'" cy="'+y+'" r="16" fill="transparent"/><circle cx="'+a+'" cy="'+y+'" r="'+(x.n===r.best?10:7)+'" fill="'+color[x.decision]+'" stroke="'+(active===x.n?'white':'#163a33')+'" stroke-width="2"/><text x="'+a+'" y="'+(y+25)+'" fill="#c0d9d2" font-size="12" text-anchor="middle">'+x.n+'</text></g>'
 });
 $('canvas').innerHTML='<svg viewBox="0 0 710 294">'+lines+nodes+'</svg>';
 $('journal').innerHTML=t.slice().reverse().filter(x=>!$('filter').value||x.decision===$('filter').value).map(x=>'<tr data-n="'+x.n+'" class="'+(x.n===active?'active':'')+'"><td><button>#'+x.n+'</button></td><td>'+esc(x.model)+'</td><td>'+ms(x.metrics)+'</td><td>'+mem(x.metrics)+'</td><td>'+(x.score?.toFixed(3)||'—')+'</td><td>'+tag(x)+'</td><td>'+esc(x.note)+'</td></tr>').join('');
 const x=t[active];compare(x);
 $('inspect').innerHTML=x?'<div class="bar"><h2>Trial #'+x.n+'</h2>'+tag(x)+'</div><p>'+esc(x.model)+' · '+(x.n?'Parent #'+x.parent:'Reference')+' · '+ms(x.metrics)+'</p><pre>'+esc(x.src||x.note)+'</pre><p>'+esc(x.idea)+' · '+esc(x.note)+'</p><div class="bar"><button id="champ">Follow winner</button><button id="parent" '+(x.n?'':'disabled')+'>Parent</button><button id="copy">Copy code</button></div>' :'<p>'+esc(r.status==='error'?r.phase:'Waiting for the first benchmark…')+'</p>';
 if(x){
  $('champ').onclick=()=>select(null);$('parent').onclick=()=>select(x.parent);
  $('copy').onclick=async()=>{await navigator.clipboard.writeText(x.src);$('copy').textContent='Copied'}
 }
}
function race(){
 const el=$('race'),models=s.run.config.models;
 el.hidden=!models.length;
 el.innerHTML='<h2>Model comparison</h2><p>Alternating turns with a shared champion. Results reflect collaboration and order, not an independent ranking.</p><div class="scroll"><table><thead><tr><th>Model</th><th>Attempts</th><th>Passed</th><th>Promoted</th><th>Best score</th><th>Reported output tokens</th></tr></thead><tbody>'+models.map(m=>{
  let a=s.trials.filter(t=>t.model===m),scores=a.filter(t=>t.metrics).map(t=>t.score);
  return '<tr><td>'+esc(m)+'</td><td>'+a.length+'</td><td>'+scores.length+'</td><td>'+a.filter(t=>t.decision==='promote').length+'</td><td>'+(scores.length?Math.min(...scores).toFixed(3):'—')+'</td><td>'+a.reduce((n,t)=>n+t.tokens,0)+'</td></tr>'
 }).join('')+'</tbody></table></div>'
}
function select(n){chosen=n;page=n===null?-2:Math.floor(n/18);draw()}
for(const id of ['canvas','journal']){
 $(id).onclick=e=>{let x=e.target.closest('[data-n]');if(x)select(+x.dataset.n)}
}
$('canvas').onkeydown=e=>{if(e.key==='Enter')select(+e.target.dataset.n)};
$('prev').onclick=()=>{page=(page===-2?Math.floor(s.run.best/18):page<0?Math.floor((s.trials.length-1)/18):page)-1;draw()};
$('next').onclick=()=>{page=(page===-2?Math.floor(s.run.best/18):page)+1;draw()};
$('filter').onchange=draw;$('history').onchange=e=>reset(e.target.value);
for(const id of ['tree','trend'])$(id).onclick=()=>{view=id;draw()};
function budget(){
 const ai=$('method').selectedIndex;
 $('budget').textContent=ai?'Up to '+(fields.trials.value-1)+' local calls · '+((fields.trials.value-1)*fields.tokens.value).toLocaleString()+' maximum requested output tokens. No paid API.':'Includes the baseline and up to 16 bundled variants. No AI or Docker required.';
 const custom=s?.custom[fields.task.value];
 if(custom&&!ai)$('budget').textContent='Compare both files in Docker. No model calls.';
 $('spec').textContent=(custom?custom.rows+' search rows · '+custom.holdout+' holdout rows. ':'')+(s?.tasks[fields.task.value]?.split('|').slice(1).join('|')||'')
}
async function method(){
 const ai=$('method').selectedIndex;
 $('ai').hidden=$('preset').hidden=!ai;fields.trials.max=ai?501:17;fields.trials.value=ai?9:17;
 const custom=s.custom[fields.task.value];
 fields.rows.parentElement.hidden=!!custom;fields.rows.disabled=!!custom;
 fields.trials.disabled=!!custom&&!ai;
 if(custom&&!ai) fields.trials.value=2;
 $('error').textContent='';budget();if(!ai)return;
 $('health').textContent='Checking local services…';$('models').innerHTML='';
 try{
  health=await api('/health');
  $('health').textContent=(health.docker?'Worker ready. ':'Build the Docker worker first. ')+(health.models.length?'Choose 1–4 local models.':'Start Ollama and pull a model.');
  $('models').innerHTML=health.models.map((m,i)=>'<label><input type="checkbox" value="'+esc(m)+'" '+(i===0?'checked':'')+'> '+esc(m)+'</label>').join('')
 }catch(e){$('error').textContent=e.message}
}
$('method').onchange=method;form.oninput=budget;
$('night').onclick=()=>{fields.minutes.value=480;fields.trials.value=301;budget()};
$('new').onclick=()=>{budget();$('error').textContent='';$('options').showModal();chooseTask()};
$('close').onclick=()=>$('options').close();
async function submit(obj,url='/start'){
 if(busy)return;busy=true;$('launch').disabled=true;
 try{let x=await api(url,obj);$('options').close();reset(x.id||uid)}
 catch(e){if($('options').open)$('error').textContent=e.message;else alert(e.message)}
 finally{busy=false;$('launch').disabled=false}
}
form.onsubmit=e=>{
 e.preventDefault();const ai=$('method').selectedIndex,models=ai?[...document.querySelectorAll('#models input:checked')].map(el=>el.value):[];
 if(ai&&!models.length){$('error').textContent='Select a local model first.';return}
 submit({...Object.fromEntries(new FormData(form)),models,memory:$('memory').checked})
};
$('first').onclick=()=>submit({task:'totals',rows:20000,trials:17});
$('pause').onclick=()=>submit({},'/pause?id='+uid);
$('resume').onclick=()=>submit({},'/resume?id='+uid);
refresh();setInterval(refresh,1250)
