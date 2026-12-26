'use strict';
let sampleFiles=null;
function syncTasks(){
 $('upload').disabled=!!s.active;
 for(const [id,info] of Object.entries(s.custom)){
  if(!Array.from(fields.task.options).some(o=>o.value===id))
   fields.task.add(new Option(s.tasks[id].split('|')[0]+' · '+id.slice(-4),id))
 }
}
function chooseTask(){
 const c=s.custom[fields.task.value],opt=$('method').options[0];
 opt.text=c?'Compare uploaded files · Docker':'Bundled programs · offline';
 opt.disabled=!!c&&!c.alt;
 if(c)$('method').selectedIndex=c.alt?0:1;
 method()
}
fields.task.onchange=chooseTask;
$('upload').onclick=()=>{
 $('importer').reset();sampleFiles=null;
 $('loaded').textContent='Includes two Python functions and four test cases.';
 $('importError').textContent='';formatInputs();$('studio').showModal()
};
$('cancelImport').onclick=()=>$('studio').close();
function formatInputs(){
 const suite=$('format').value==='suite';
 $('pair').hidden=suite;$('suitePanel').hidden=!suite;
}
$('format').onchange=formatInputs;
$('sample').onclick=async()=>{
 try{
  sampleFiles=await api('/sample');
  $('importer').reset();
  $('projectName').value='Net sales by store';
  $('rules').value='List of dictionaries with store (string), amount (integer), valid (boolean). Return an object summing valid amounts per store. Include refunds and stores with no valid sales at zero.';
  $('format').value='suite';formatInputs();
  $('loaded').textContent='Loaded refunds.py, one_pass.py and cases.json. Selecting a file overrides its example.';
 }catch(err){$('importError').textContent=err.message}
};
async function fileText(id,fallback){
 const file=$(id).files[0];
 if(!file)return sampleFiles?.[fallback]||'';
 if(file.size>8000000)throw Error('File too large');
 return file.text()
}
$('importer').onsubmit=async ev=>{
 ev.preventDefault();$('save').disabled=true;$('importError').textContent='';
 try{
  const data={name:$('projectName').value,rules:$('rules').value,format:$('format').value,
   source:await fileText('original','refunds.py'),alternative:await fileText('alternate','one_pass.py')};
  if(!data.source)throw Error('Choose the original Python file.');
  if(data.format==='suite'){
   data.suite=await fileText('suite','cases.json');
   if(!data.suite)throw Error('Choose a JSON suite.');
  }else for(const group of ['search','holdout']){
   const file=$(group).files[0];
   if(!file)throw Error('Choose the '+group+' dataset.');
   const expected=$(group+'Expected').value;
   try{JSON.parse(expected)}catch{throw Error('Enter valid expected JSON for '+group)}
   data[group]={kind:file.name.toLowerCase().endsWith('.csv')?'csv':'json',text:await fileText(group),expected}
  }
  const result=await api('/project',data);
  await refresh();
  if(!s.custom[result.task])await refresh();
  $('studio').close();fields.task.value=result.task;chooseTask();$('options').showModal()
 }catch(err){$('importError').textContent=err.message}
 finally{$('save').disabled=false}
};
function compare(x){
 const box=$('comparison'),base=s.trials[0],r=s.run;
 box.hidden=!x||!base;
 if(box.hidden)return;
 const ready=!!r.hold&&r.best===x.n&&x.n!==0;
 const panel=(t,name)=>'<section><div class="bar"><strong>'+name+'</strong><small>'+ms(t.metrics)+' · '+mem(t.metrics)+'</small></div><pre>'+esc(t.src||t.note)+'</pre></section>';
 box.innerHTML='<div class="bar"><h2>Code comparison</h2><div id="tools"></div></div><div class="pair">'+panel(base,'Original')+panel(x,'Trial #'+x.n)+'</div><span>Search measurements · select a node to change the right pane. Follow winner for export options.</span>';
 if(!ready)return;
 $('tools').innerHTML='<button id="download">Save .py</button> <button id="draft" class="dark">Draft PR</button>';
 $('download').onclick=()=>{
  const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([x.src],{type:'text/plain'}));
  link.download='winner-'+r.id+'.py';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000)
 };
 $('draft').onclick=()=>{
  $('sendPR').reset();$('prError').textContent='';
  $('target').value=s.custom[r.config.task]?'solve.py':'challenges/'+r.config.task+'.py';
  $('outgoing').innerHTML='<p>Only the following source, run ID and a generic summary will be sent. No dataset or expected result files are attached.</p><pre>'+esc(x.src)+'</pre>';
  $('sendPR').dataset.id=r.id;$('sendPR').dataset.trial=x.n;
  confirmLabel();$('publish').showModal()
 }
}
$('cancelPR').onclick=()=>$('publish').close();
function confirmLabel(){
 $('confirmText').textContent='To confirm publication type '+$('repo').value.trim()+'/'+$('target').value.trim()
}
$('repo').oninput=$('target').oninput=confirmLabel;
$('sendPR').onsubmit=async ev=>{
 ev.preventDefault();$('send').disabled=true;
 try{
  const data=$('sendPR').dataset;
  const response=await api('/pr?id='+data.id,{repo:$('repo').value,file:$('target').value,confirm:$('confirmPath').value,trial:+data.trial});
  $('prError').textContent='Draft created · '+response.url
 }catch(err){$('prError').textContent=err.message}
 finally{$('send').disabled=false}
};
