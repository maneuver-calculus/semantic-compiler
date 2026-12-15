'use strict';
const $=id=>document.getElementById(id);
const data=JSON.parse($('data').textContent), {index:{rows,tactics},facts}=data;
const {project,measure,lenses,unique}=NavigatorEngine;
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const raw=v=>`<pre>${esc(JSON.stringify(v,null,2))}</pre>`;
const details=(label,html)=>`<details><summary>${esc(label)}</summary>${html}</details>`;
const options=(items,first='')=>(first?`<option value="">${esc(first)}</option>`:'')+
  Object.entries(items).map(([k,v])=>`<option value="${esc(k)}">${esc(v)}</option>`).join('');
const labels=list=>Object.fromEntries(list.map(x=>[x,x]));
const button=(id,text=id)=>`<button class="link" data-id="${esc(id)}">${esc(text)}</button>`;
const val=id=>$(id).value;
const pressed=id=>$(id).getAttribute('aria-pressed')==='true';
const set=(id,on)=>$(id).setAttribute('aria-pressed',String(on));
const frame=$('matrix'), drawer=$('drawer'), tip=$('tip'), cache=new Map();
let graph, chosen={...data.chosen}, mc=false, opened=new Set(), closed=new Set(), historyStack=[];
const lens=()=>lenses[val('lens')], score=p=>measure(p,val('lens'));
const term=(plain,formal)=>mc?formal:plain;
const what=()=>term('behavior','maneuver');
const placement={complete:'Complete',partial:'Partial roster',unresolved:'Unresolved',empty:'No direct examples',missing:'Missing map'};
const isMapping=()=>val('lens')==='mapping';
const scope=()=>[val('platform')||'All platforms',val('environment')||'General'].join(' · ');
function theme(dark){
  document.documentElement.classList.toggle('dark',dark);
  $('theme').textContent=dark?'Light mode':'Dark mode';
}
let pref;
try {pref=localStorage.getItem('mc-nav-theme')}catch{}
theme(pref?pref==='dark':matchMedia('(prefers-color-scheme: dark)').matches);
$('theme').onclick=()=>{
  const dark=!document.documentElement.classList.contains('dark');
  theme(dark);
  try {localStorage.setItem('mc-nav-theme',dark?'dark':'light')}catch{}
};
document.body.classList.toggle('demo',data.demo);
$('edition').textContent=`Maneuver Calculus   /   ATT&CK v${data.index.release}   /   ${data.date}`;
$('lens').innerHTML=options(Object.fromEntries(Object.entries(lenses).map(([k,v])=>[k,v.name])));
$('platform').innerHTML=options(labels(unique(Object.values(rows).flatMap(t=>t.platforms)).sort()),'All platforms');
$('environment').innerHTML=options(labels(facts.environments),facts.environments.length?'':'General');
$('tactic').innerHTML=options(tactics,'All tactics');
$('path').innerHTML=options(Object.fromEntries(Object.values(facts.records.chains).map(c=>[c.id,c.name||c.id])),'All sequences');
function reset(){
  $('lens').value=data.demo?'detect':'mapping';
  $('platform').value=data.platform;
  $('environment').value=data.environment;
  for(const id of ['query','tactic','path','placement']) $(id).value='';
  for(const [id,versions] of Object.entries(data.versions)){
    for(const [key,v] of Object.entries(versions)) if(v.preview){delete versions[key];cache.delete(key)}
    if(!Object.keys(versions).length) delete data.versions[id];
  }
  chosen={...data.chosen};
  set('mapped',false);set('expand',false);set('strips',true);opened.clear();closed.clear();
  frame.scrollTo(0,0); rebuild();
}
function rebuild(){
  graph=project(data,chosen,val('platform'),val('environment'),val('lens')==='chain'?val('path'):'');
  draw();
}
function count(p,m=score(p)){
  if(!p.entries.length) return 'Outside scope';
  if(m.implementations) return [m.n?m.n+' descriptions':'',m.implementations+' modeled'].filter(Boolean).join(' · ');
  if(m.conflicts && !m.n) return m.conflicts+' conflicting';
  if(isMapping() && p.entries.every(d=>d.state==='empty'))return placement.empty;
  if(!m.known) return val('lens')==='mapping'?'Not yet mapped':val('lens')==='variants'?'No descriptions':'Unknown';
  return `${m.n} / ${m.d} ${lens().unit||'modeled'}`;
}
function describe(p){
  const m=score(p);
  return [lens().label+' · '+count(p,m),
    `${p.cores} ${what()}s · ${p.procedures} procedures · ${p.variants} descriptions`,
    `${p.groups.size} modeled implementations · ${p.band} with a spanning rule`,
    scope()].join('\n');
}
function cell(id,child,expanded){
  const p=graph.cells.get(id), t=rows[id], m=score(p), kids=graph.children.get(id)||[];
  const outside=!p.entries.length;
  let marks=m.segments.map(s=>s.state);
  if(kids.length){
    marks=kids.map(k=>{
      const r=score(graph.cells.get(k));
      return r.n||r.implementations?'yes':r.segments.some(x=>x.state==='gap')?'gap':'unknown';
    });
  }
  const strip=pressed('strips') && marks.length?`<span class="strip">${marks.map(s=>`<i class="${s}"></i>`).join('')}</span>`:'';
  const band=p.band?`<span class="band" style="height:${100*p.band/p.groups.size}%"></span>`:'';
  const toggle=kids.length?`<button class="toggle" aria-label="Sub-techniques of ${id}" aria-expanded="${expanded}" data-expand="${id}">${expanded?'−':'+'}<br>${kids.length}</button>`:'';
  const test=val('lens')==='robust'?Math.max(0,...[...p.groups.values()].flat().flatMap(r=>r.rules.map(x=>x.robustness||0))):0;
  const mark=test?' · '+'●'.repeat(test)+'○'.repeat(5-test):'';
  const direct=graph.direct.get(id);
  const state=direct.scope?direct.state:'outside';
  const note=isMapping()?(!direct.scope?'Outside':placement[state]+(state==='unresolved'?' · '+direct.map.counts.unplaced:'')):
    m.conflicts?'Conflict':outside?'Outside':m.implementations?m.implementations+' IDs':m.known?m.n+'/'+m.d:m.d && !lens().unit?'?':'';
  return `<div class="row ${child?'child':''}"><button data-id="${id}" data-tip="${esc(id+' '+t.name+'\n'+describe(p))}" class="cell ${outside?'out':isMapping()?state:m.tone}">${band}${esc(t.name)}<small>${id} ${note}${mark}</small>${strip}</button>${toggle}</div>`;
}
function draw(){
  tip.hidden=true;
  const query=val('query').trim().toLowerCase(), all=graph.all;
  const matches=id=>{
    const d=graph.direct.get(id);
    return (!val('placement') || (d.scope && d.state===val('placement'))) &&
      (id+' '+rows[id].name+' '+(d.map?.terms||'')).toLowerCase().includes(query);
  };
  const show=id=>!pressed('mapped')||graph.cells.get(id).mapped.length;
  const multiple=Object.values(data.versions).filter(v=>Object.keys(v).length>1).length;
  const previews=Object.keys(chosen).filter(id=>data.versions[id][chosen[id]].preview);
  $('mode').textContent=(previews.length?'Unverified session preview · '+previews.join(', ')+' · ':'')+(data.demo?'Demonstration · Synthetic implementation, rule and test data':'Research · Published and supplied records')+
     (multiple?` · ${multiple} with alternate revisions — choose in Sources`:'');
  $('shortcuts').innerHTML=(all.mapped.length<=5?all.mapped:[]).map(d=>button(d.id)).join(' ');
  $('summary').textContent=`${all.mapped.length} mapped · ${all.cores} ${what()}s · ${all.groups.size} modeled implementations ›`;
  if(data.revision)$('mode').textContent+=' · Enterprise '+data.revision.slice(0,12);
  $('pathLabel').hidden=val('lens')!=='chain';
  $('legend').innerHTML=`<b>${lens().label}</b><span><i class="mark yes"></i>Recorded</span><span><i class="mark"></i>Unknown</span>`+
    (isMapping()?'<span>Direct state · complete, unresolved, no examples or missing</span>':'')+
    (!lens().unit?'<span><i class="mark gap"></i>Confirmed gap</span><span><i class="mark missing"></i>Telemetry missing</span>':'')+
    (all.band?' <span>Left edge · spanning rule reach</span>':'')+
    (val('lens')==='robust'?' <span>Dots · highest assessment</span>':'')+
    '<span>Headers include the full scoped tactic</span>';
  if(isMapping()){
    const tally=state=>all.entries.filter(d=>d.state===state).length;
    $('legend').innerHTML='<b>Direct placements</b>'+Object.entries(placement).map(([state,label])=>
      `<span><i class="mark ${state}"></i>${label} · ${tally(state)}</span>`).join('')+
      '<span>Headers count mapped entries in scope</span>';
  }
  $('expand').textContent=pressed('expand')?'Collapse all':'Expand all';
  const result=[];
  for(const [key,ids] of graph.columns){
    if(val('tactic') && val('tactic')!==key) continue;
    const cells=[];
    for(const id of ids){
      const children=graph.children.get(id)||[], hits=children.filter(c=>matches(c)&&show(c));
      if(!show(id)||(!matches(id)&&!hits.length)) continue;
      const expanded=opened.has(id)||!!((query||val('placement')) && hits.length && !closed.has(id));
      cells.push(cell(id,false,expanded));
      if(expanded) for(const child of matches(id)&&!val('placement')?children:hits) if(show(child)) cells.push(cell(child,true,false));
    }
    if(!cells.length) continue;
    const p=graph.headers.get(key),m=score(p);
    result.push(`<section class="column"><button class="head" data-tactic="${key}" data-tip="${esc(describe(p))}"><span>${esc(tactics[key])}</span><div class="track"><b style="width:${m.d?100*m.n/m.d:0}%"></b></div><small>${count(p,m)}</small></button>${cells.join('')}</section>`);
  }
  frame.innerHTML=result.join('')||'<p>No matches. Clear the filters or reset.</p>';
  routes();
}
function routes(){
  $('route').innerHTML='';
  frame.querySelector('svg')?.remove();
  if(val('lens')!=='chain') return;
  const chains=Object.values(facts.records.chains).filter(c=>(!val('path')||c.id===val('path')) &&
    (!c.environment||c.environment===val('environment')) &&
    (!val('platform')||!c.platforms?.length||c.platforms.includes(val('platform'))));
  if(!chains.length){$('route').textContent='No explicit sequences in scope';return}
  const paths=[];
  for(const c of chains){
    let prev=null;
    const steps=graph.chainSteps(c).map((ids,i)=>{
      const nodes=ids.map(id=>frame.querySelector(`[data-id="${id}"]`) ||
        frame.querySelector(`[data-id="${rows[id].parent}"]`)).filter(Boolean);
      for(const el of nodes) el.classList.add('active');
      const el=nodes[0];
      if(el){
        const point=[el.offsetLeft+el.offsetWidth/2,el.offsetTop+el.offsetHeight/2];
        if(prev) paths.push(`<path d="M${prev.join(' ')} L${point.join(' ')}"/>`);
        prev=point;
      }else prev=null;
      return ids.length?ids.map(id=>button(id,(i+1)+' · '+id)).join(' / '):'Outside scope';
    });
    $('route').innerHTML+=`<span>${esc(c.name||c.id)}</span>${steps.join(' → ')}`;
  }
  frame.insertAdjacentHTML('beforeend',`<svg aria-hidden="true" width="${frame.scrollWidth}" height="${frame.scrollHeight}" fill="none" stroke="currentColor" stroke-width="2.5" stroke-dasharray="5 3">${paths.join('')}</svg>`);
}
window.addEventListener('resize',routes);
frame.onpointermove=e=>{
  const el=e.target.closest('[data-tip]');
  if(!el || e.pointerType==='touch'){tip.hidden=true;return}
  tip.textContent=el.dataset.tip;tip.hidden=false;
  tip.style.left=Math.max(0,Math.min(innerWidth-tip.offsetWidth-6,e.clientX+14))+'px';
  tip.style.top=Math.max(0,Math.min(innerHeight-tip.offsetHeight-6,e.clientY+14))+'px';
};
frame.onpointerleave=frame.onscroll=()=>tip.hidden=true;
async function inflate(id){
  const binary=atob($(id).textContent);
  const bytes=new Uint8Array(binary.length);
  for(let i=0;i<bytes.length;i++)bytes[i]=binary.charCodeAt(i);
  const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Response(stream).text();
}
async function unpack(key){
  if(cache.has(key))return cache.get(key);
  const {techniques,fetches,...metadata}=JSON.parse(await inflate('atlas-'+key));
  return {group:techniques[0],fetches,metadata};
}
async function loadDetail(key){
  if(cache.has(key))return;
  const detail=await unpack(key);
  const recent=[...cache.keys()].filter(k=>$('atlas-'+k) && k!==chosen[current()]);
  if(recent.length>=5)cache.delete(recent[0]);
  cache.set(key,detail);
}
function read(key){
  if(!cache.has(key))throw Error('Mapping has not loaded');
  return cache.get(key);
}
function sourceMenu(id){
  const versions=data.versions[id];
  if(!versions) return '';
  const names=Object.fromEntries(Object.entries(versions).map(([k,v])=>
    [k,`${v.origins.map(o=>o.label).join(' + ')} · ${v.date||v.schema} · ${k.slice(0,12)}`]));
  return `<label>${id} · Mapping source<select data-source="${id}">${options(names).replace('value="'+chosen[id]+'"','selected value="'+chosen[id]+'"')}</select></label>`;
}
function mapping(d){
  const v=d.map;
  if(!v) return '<p>'+placement[d.state]+'</p>';
  const {group:g,metadata}=read(v.key);
  const status=(v.preview?'Unverified session preview · ':'')+(!v.reviewed?'Partial roster':
    v.counts.unplaced?'Partially mapped · '+v.counts.unplaced+' unresolved':'Complete procedure placements');
  const link=v.origins.find(o=>o.link)?.link;
  return `<h3>${status}</h3><p>${v.counts.placed} of ${v.counts.procedures} procedures placed · ${v.variants} descriptions</p>
    ${sourceMenu(d.id)}
    ${ $('map-'+v.key)?'<details id="connected"><summary>Connected maneuver map</summary><p>Select a heading or procedure. Scroll the map to inspect large rosters.</p><button id="resize">Fit map</button><div id="drawing" tabindex="0"></div></details>':''}
    ${link?`<p><a class="map" target="_blank" rel="noopener" href="${esc(link)}">Open published maneuver map ↗</a></p>`:''}
    ${details('Publication and provenance',raw(v)+raw(metadata))}
    <h3>${term('Proposed behaviors','Proposed maneuver cores')}</h3>`+
    g.cores.map((c,i)=>`<details class="core"><summary>${esc(c.name||c.id)} · ${c.procedures.length}</summary>
      <small>${esc(c.id)}</small>${[['P','Preconditions'],['m','Mechanism'],['Q','Postconditions'],['boundary','Boundary'],['unknowns','Unknowns']].map(([k,t])=>
      c[k]?`<p><strong>${term(t,k+' · '+t)}</strong>   ${esc([c[k]].flat().join(' · '))}</p>`:'').join('')}
      <button data-filter="${i}">Show related procedures</button></details>`).join('')+
    `<h3>Procedure examples and evidence</h3><label>Filter procedures<select id="coreFilter">${options(Object.fromEntries(g.cores.map((c,i)=>[i,c.name||c.id])),'All placements')}<option value="open">Unresolved</option></select></label>
     <input id="find" aria-label="Find procedure or description" placeholder="Subject, variant or ID"><div id="procedures"></div>`;
}
function procedures(){
  const {group:g}=read(chosen[current()]), f=val('coreFilter'), q=val('find').toLowerCase();
  $('procedures').innerHTML=g.procedures.map((p,i)=>{
    if(f==='open'?p.memberships.length:f&&!p.memberships.some(m=>m.core===g.cores[f].id)) return '';
    if(![p.id,p.subject,...p.memberships.map(m=>m.variant)].join(' ').toLowerCase().includes(q)) return '';
    return `<details class="procedure"><summary>${esc(p.subject)} · ${esc(p.evidence)}</summary><div data-procedure="${i}"></div></details>`;
  }).join('')||'<p>No matching procedures</p>';
}
function evidence(el){
  const {group:g,fetches}=read(chosen[current()]), p=g.procedures[el.dataset.procedure];
  el.innerHTML=`<small>${esc(p.id)} · ${esc(p.revision)}</small><p>${esc(p.catalog_open)}</p>`+
    (p.alternatives?.length?details('Alternatives',raw(p.alternatives)):'')+
    p.memberships.map(m=>`<p><strong>${esc(g.cores.find(c=>c.id===m.core)?.name||m.core)}</strong> · ${esc(m.variant)}</p>
    <p>${esc(m.rationale)}</p><small>${esc(m.basis)} · ${esc(m.warrants.join(', '))}</small>`).join('')+
    p.citations.map(c=>details((c.expected_title||c.key)+' · '+c.status,
      (/^https?:\/\//i.test(c.url)?`<a href="${esc(c.url)}" target="_blank" rel="noopener noreferrer">Cited source ↗</a>`:'')+
      c.warrants.map(w=>(w.alternate_fetch?details('Alternate edition · '+w.w,raw(fetches[w.alternate_fetch])):'')+`<p>${esc(w.claim)}</p><p>${esc(w.support)} · ${esc(w.limit)}</p><small>${esc(w.locator)} · ${esc(w.w)}</small>`).join('')+
      details('Citation and receipt',raw(c)+raw(fetches[c.fetch])))).join('')+details('Procedure record',raw(p));
}
$('body').addEventListener('toggle',e=>{
  if(!e.target.isConnected||!e.target.matches('.procedure'))return;
  const el=e.target.querySelector('[data-procedure]');
  if(el && e.target.open && !el.children.length) evidence(el);
},true);
function rollup(p){
  const m=score(p);
  const ids=p.entries.map(d=>d.id);
  const unresolved=p.mapped.reduce((n,d)=>n+d.map.counts.unplaced,0);
  return `<p class="muted">${esc(scope())} · ${lens().label}</p><h3>${count(p,m)}</h3>
    <p>${p.mapped.length} mapped entries · ${p.cores} ${what()}s · ${p.procedures} procedures · ${unresolved} unresolved · ${p.memberships} memberships · ${p.variants} descriptions</p>
    <p>${p.groups.size} distinct modeled implementations · ${p.band} with spanning rules</p>`+
    (!lens().unit && m.segments.length?`<p>${m.known} with relevant evidence · ${m.d-m.known} unknown. Counts refer only to modeled identities.</p>`:'')+
    details('Inspect scope and source records',`<p>Direct entries in scope</p>${ids.map(id=>button(id)).join(' ')}`+
      raw({lens:lens().label,numerator:m.known?m.n:null,denominator:m.d,scope:scope(),
        mappings:p.mapped.map(d=>({id:d.id,key:d.map.key,origins:d.map.origins})),implementations:[...p.groups].map(([id,group],i)=>
        ({id,mark:m.segments[i],records:group.map(r=>({technique:r.item.technique,id:r.key,links:Object.fromEntries(['rules','telemetry','validations','gaps','chains','observables','groundings'].map(k=>[k,r[k].map(x=>x.id||x.grounding)]))}))}))}));
}
function relationships(group){
  const links=new Map();
  for(const r of group){
    for(const [prefix,key] of [['m',r.item.maneuver],...r.observables.map(o=>['o',o.id])]){
      const ids=graph.related.get(prefix+key);
      if(ids?.size>1) links.set(prefix+key,`<p>${prefix==='m'?term('Shared behavior','Invariant core'):'Shared observable'} · ${esc(key)}<br>${[...ids].map(id=>button(id)).join(' ↔ ')}</p>`);
    }
    for(const chain of r.chains) links.set('c'+chain.id,`<p>${esc(chain.name||chain.id)} · ${graph.chainSteps(chain).map(ids=>ids.map(id=>button(id)).join(' / ')||'Outside scope').join(' → ')}</p>`);
  }
  return links.size?'<h3>Explicit relationships</h3>'+[...links.values()].join(''):'';
}
function trace(r){
  const groups=['observables','telemetry','rules','validations','gaps','groundings','chains'];
  const factsList=[['implementations',r.item],...groups.flatMap(k=>r[k].map(v=>[k,v]))];
  const core=r.item.atlas_core, v=graph.direct.get(r.item.technique).map;
  const coreRecord=core && v && (cache.get(v.key)?.group.cores.find(c=>c.id===core) || (v.cores.includes(core)?{name:'Linked local definition'}:null));
  return `<p>${button(r.item.technique)} · ${esc(r.key)} · ${esc(r.item.maneuver)}</p>`+
    (core?`<p>${esc(core)} · ${esc(coreRecord?.name||'No match in selected mapping')}</p>`:'')+
    details('Platform evidence',raw(r.availability))+
    factsList.map(([k,v])=>details(k+' · '+(v.name||v.id||v.grounding),
      raw(v)+`<small>${esc(facts.sources[k][v.id||v.grounding]?.join(', '))}</small>`)).join('');
}
function grid(p){
  if(!p.groups.size) return '';
  const all=[...p.groups.values()].flat(), rules=unique(all.flatMap(r=>r.rules));
  const dots=n=>n?'●'.repeat(n)+'○'.repeat(5-n)+' L'+n:'Unassessed';
  return `<h3>Implementation × rule</h3><p class="muted">● mapped · ◆ spanning · ? unknown. Open an identity for its evidence.</p>
    <div class="scroll"><table><thead><tr><th>Implementation</th><th>Telemetry</th><th>Rule</th>${rules.map(r=>`<th>${esc(r.name||r.id)}</th>`).join('')}<th>Results</th></tr></thead><tbody>`+
    [...p.groups].map(([id,g])=>{
      const statuses=unique(g.flatMap(r=>r.telemetry.map(x=>x.status)));
      const detection=NavigatorEngine.coverage(g,'detect');
      const observation=NavigatorEngine.coverage(g,'observe');
      const gap=detection.gapPlatforms.length>0;
      const rule=g.some(r=>r.rules.length);
      return `<tr><td>${esc(g[0].item.name||id)}<br><small>${esc(id)}</small></td>
        <td>${observation.conflict?'Conflicting · ':''}${esc(statuses.join(', ')||'Unknown')}${g.some(r=>r.telemetryGap)?' · gap':''}</td>
        <td>${detection.conflict?'Conflicting':rule?'Mapped'+(gap?' · Gap on '+esc(detection.gapPlatforms.join(', ')):''):gap?'Gap':'Unknown'}</td>`+
        rules.map(rule=>`<td>${g.some(r=>r.rules.includes(rule))?(g.some(r=>r.spans.includes(rule))?'◆':'●'):'?'}</td>`).join('')+
        `<td>${esc(g.flatMap(r=>r.validations.map(v=>v.result)).join(', ')||'Unknown')}</td></tr>`;
    }).join('')+'</tbody></table></div>'+
    rules.map(r=>`<p><strong>${esc(r.name||r.id)}</strong> · ${dots(r.robustness)} · precision ${esc(r.precision??'unknown')} · ${r.tested===true?'tested':r.tested===false?'untested':'test status unknown'}</p><p class="muted">${esc([r.conditions||[]].flat().map(x=>typeof x==='string'?x:JSON.stringify(x)).join(' · '))}</p>`).join('')+
    relationships(all)+`<h3>Implementation evidence</h3>`+
    [...p.groups].map(([id,g])=>details(id+' · '+(g[0].item.name||'Source records'),g.map(trace).join(''))).join('');
}
function technique(id){
  const d=graph.direct.get(id), p=graph.cells.get(id), kids=graph.children.get(id)||[];
  return rollup(p)+`<p class="muted">${esc(rows[id].platforms.join(' · '))}</p>`+
    (kids.length?`<h3>Sub-techniques</h3>${kids.map(k=>button(k,k+' '+rows[k].name+' · '+count(graph.cells.get(k)))).join(' ')}
    <h3>${id} · Direct records</h3>`:'')+
    (d.scope?mapping(d):'<p>Direct entry outside selected scope</p>')+grid(graph.pool([id]))+
    (kids.length&&p.groups.size?details('Parent and sub-technique implementation union',grid(p)):'');
}
function about(){
  return `<h3>${data.demo?'Demonstration · synthetic':'Research'} · ${data.date}</h3>
    <p>Local snapshot of MITRE ATT&CK Enterprise ${data.index.release}. Select a header to inspect its union. Use + to expand a parent and select a name for direct records.</p>
    <p>Mapping counts direct catalog entries with a snapshot. The variant lens counts descriptions on memberships. Neither defines implementation identity.</p>
    <p>Other lenses count distinct modeled identities with the named evidence. Pale, medium and solid blue denote a positive share below half, at least half and all. A neutral cell can still have incomplete records. Dashed frames mean outside scope.</p>
    <p>Variant cells show distinct modeled IDs where supplied. Otherwise the ratio counts descriptions on memberships.</p>
    <p>Parent strips summarize children. Leaf segments represent identities. A striped mark means conflicting evidence. Amber marks explicit gaps, gray marks missing telemetry. A spanning rule describes modeled reach. Validation includes every recorded outcome.</p>
    <p>Search and Mapped only change visibility. Scope changes the roll-ups. Mapping rosters retain their published scope. The environment starts at the first supplied name unless selected during generation.</p>
    <button id="export">Export snapshot as Markdown</button>
    ${data.gallery?`<a href="${esc(data.gallery)}">Mapping gallery</a>`:''}
    <h3>Mapping sources</h3>
    <label>Preview atlas JSON for this session<input id="import" type="file" accept=".json"></label>
    <p class="muted">Preview checks structure and catalog pin only. Use --atlas for checked generation. Reset discards previews.</p>
    <p role="status" id="notice"></p><p>One active revision per entry. Explicit inputs take precedence over workspace publications, then the selected base corpus. Last supplied wins within a group.</p>
    <p>${Object.keys(chosen).length} active mappings · ${esc(data.revision||'Local selection')}</p>
    ${Object.keys(data.versions).filter(id=>Object.keys(data.versions[id]).length>1).map(sourceMenu).join('')}
    <h3>Attribution</h3>
    ${details("MITRE ATT&CK license",'<pre>'+esc(data.attackLicense)+'</pre>')}<p>Copyright 2015–2026, The MITRE Corporation. MITRE ATT&CK and ATT&CK are registered trademarks of The MITRE Corporation.</p>
    <p>Adapted from Implementation-Level Navigator 0.1.0 and whiteboard 0.15.0. Informed by CTID’s Detection Coverage Calculator and Antonia Feffer, “Beyond the Heatmap: A New Way to Measure Detection Coverage” (2026).</p>
    <small>Enterprise bundle SHA-256 · ${data.index.digest}</small>`;
}
async function exportReport(){
  const control=$('export'), selection={...chosen};
  control.disabled=true;
  const lines=['# Enterprise Navigator · '+(data.demo?'Synthetic demonstration':'Research'),data.date,scope(), 'MITRE ATT&CK © 2015–2026 The MITRE Corporation. Adapted from Implementation-Level Navigator 0.1.0, informed by CTID’s Detection Coverage Calculator and Antonia Feffer, Beyond the Heatmap (2026).',
    '## MITRE ATT&CK license',data.attackLicense,
    'Lens · '+lens().label, 'Direct catalog entries and family unions. Counts apply only to modeled identities. Unknown means no relevant evidence. Search changes visibility only.',
    'MITRE ATT&CK Enterprise '+data.index.release+' · '+data.index.digest,'## Tactics'];
  for(const [key,p] of graph.headers) lines.push('- '+tactics[key]+' · '+count(p));
  lines.push('## Techniques');
  for(const [key,p] of graph.cells) lines.push('- '+key+' '+rows[key].name+' · '+count(p)+' · '+placement[graph.direct.get(key).state]+' · '+(chosen[key]||'No direct map'));
  function record(title,obj){
    lines.push('## '+title,'    '+JSON.stringify(obj,null,2).replaceAll('\n','\n    '));
  }
  if(val('lens')==='detect' || val('lens')==='observe'){
    record('Scoped coverage', [...graph.all.groups].map(([id,g])=>({
      id,...NavigatorEngine.coverage(g,val('lens')),platforms:g.flatMap(r=>r.availability)
    })));
  }
  if(val('lens')==='chain'){
    record('Scoped sequences',Object.values(facts.records.chains)
      .map(c=>({id:c.id,steps:graph.chainSteps(c)})).filter(c=>c.steps.some(ids=>ids.length)));
  }
  record('Selection',{origins:Object.fromEntries(Object.keys(chosen).map(id=>[id,data.versions[id][chosen[id]].origins])),chosen,revision:data.revision,placement:val('placement'),chain:val('path'),tactic:val('tactic'),query:val('query'),mapped:pressed('mapped'),mc});
  const parts=[];
  const flush=()=>{parts.push(new Blob([lines.join('\n\n')+'\n\n']));lines.length=0};
  for(const [id,key] of Object.entries(selection)){
    control.textContent='Exporting '+id;
    record(id+' · '+key,await unpack(key));
    flush();
  }
  control.disabled=false;control.textContent='Export snapshot as Markdown';
  record('Evidence inputs and relationships',facts);
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([...parts,lines.join('\n\n')],{type:'text/markdown'}));
  a.download='navigator-'+(data.demo?'demo':'research')+'.md';a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),10000);
}
const current=()=>historyStack.at(-1)?.id;
let request=0;
async function panel(id,restore=false){
  const ticket=++request;
  if(chosen[id]){
    try{await loadDetail(chosen[id])}catch(err){
      $('mode').textContent='Cannot open compressed atlas · '+err.message;
      return;
    }
    if(ticket!==request)return;
  }
  tip.hidden=true;
  if(!restore){
    if(historyStack.length) historyStack.at(-1).scroll=drawer.scrollTop;
    historyStack.push({id,scroll:0});
  }
  const p=id==='all'?graph.all:graph.headers.get(id);
  $('title').textContent=id==='guide'?'Sources & guide':p?tactics[id]||'Enterprise overview':id+' · '+rows[id].name;
  $('body').innerHTML=id==='guide'?about():p?rollup(p)+
    '<h3>Mapped entries</h3>'+p.mapped.map(d=>button(d.id,d.id+' '+rows[d.id].name)).join(' ')+
    (p.groups.size?'<h3>Modeled entries</h3>'+p.entries.filter(d=>d.items.length).map(d=>button(d.id)).join(' '):''):technique(id);
  $('back').hidden=historyStack.length<2;
  if(!drawer.open) drawer.showModal();
  $('close').focus();drawer.scrollTop=historyStack.at(-1).scroll;
  if($('procedures')) procedures();
}
drawer.onclose=()=>{request++;historyStack=[]};
$('close').onclick=()=>drawer.close();
$('back').onclick=()=>{historyStack.pop();panel(current(),true)};
$('about').onclick=()=>panel('guide');
$('summary').onclick=()=>panel('all');
document.addEventListener('click',e=>{
  const b=e.target.closest('button'); if(!b)return;
  const {id,expand,tactic,filter}=b.dataset;
  if(id||tactic)panel(id||tactic);
  if(expand){
    if(b.getAttribute('aria-expanded')==='true'){opened.delete(expand);closed.add(expand)}
    else {opened.add(expand);closed.delete(expand)}
    const col=b.closest('.column').querySelector('.head').dataset.tactic;
    draw();
    frame.querySelector(`[data-tactic="${col}"]`).parentElement.querySelector(`[data-expand="${expand}"]`).focus({preventScroll:true});
  }
  if(filter!==undefined){$('coreFilter').value=filter;procedures();$('find').focus()}
  if(b.id==='export')exportReport();
  if(b.id==='resize'){
    const fit=$('drawing').classList.toggle('fit');
    b.textContent=fit?'Actual size':'Fit map';
  }
});
$('body').onchange=async e=>{
  if(e.target.id==='import' && e.target.files.length){
    try{
      const staged=await previewAtlas(e.target.files[0],data);
      if(!e.target.isConnected || !drawer.open)return;
      for(const [tid,{summary,detail}] of staged){
        (data.versions[tid]??={})[summary.key]=summary;
        cache.set(summary.key,detail);chosen[tid]=summary.key;
      }
      rebuild();panel([...staged.keys()][0]);
    }catch(err){if($('notice'))$('notice').textContent='Import failed · '+err.message}
    return;
  }
  const id=e.target.dataset.source;
  if(id){
    chosen[id]=e.target.value;rebuild();
    historyStack.at(-1).scroll=drawer.scrollTop;panel(current(),true);
  }
  if(e.target.id==='coreFilter')procedures();
};
$('body').oninput=e=>{if(e.target.id==='find')procedures()};
$('terms').onclick=()=>{
  mc=!mc;$('terms').textContent=mc?'Use plain English':'Use MC terms';draw();
};
for(const id of ['platform','environment','path','lens']) $(id).onchange=rebuild;
$('placement').onchange=$('tactic').onchange=$('query').oninput=()=>{closed.clear();frame.scrollTo(0,0);draw()};
for(const id of ['mapped','expand','strips']) $(id).onclick=()=>{
  set(id,!pressed(id));
  if(id==='expand'){
    opened=new Set(pressed(id)?graph.children.keys():[]);
    closed=new Set(pressed(id)?[]:graph.children.keys());
  }
  draw();
};
$('reset').onclick=reset;
reset();

$('body').addEventListener('toggle',async e=>{
  if(e.target.id!=='connected'||!e.target.open)return;
  const box=$('drawing');
  if(!box || box.children.length)return;
  box.innerHTML=await inflate('map-'+chosen[current()]);
  const svg=box.querySelector('svg');
  svg.style.width=svg.viewBox.baseVal.width+'px';
  box.onclick=event=>{
    const link=event.target.closest('a');
    if(!link)return;
    event.preventDefault();
    const rid=link.dataset.row;
    if(rid){
      $('coreFilter').value='';$('find').value=rid;procedures();
      const row=$('procedures').querySelector('details');
      if(row){row.open=true;row.querySelector('summary').focus()}
    }else{
      const index=Number(link.closest('.branch').dataset.code)-1;
      const core=document.querySelectorAll('.core')[index];
      core.open=true;core.querySelector('summary').focus();
    }
  };
},true);
