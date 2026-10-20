import {accountLabel, describeRoute, memberRecords, taskChoice, exactPresentation} from '/scene.js';
import {renderMap} from '/map.js';

const $ = id => document.getElementById(id);
const fragment = new URLSearchParams(location.hash.slice(1));
if (fragment.has('capability')) {
  sessionStorage.setItem('swss-capability', fragment.get('capability'));
  history.replaceState(null, '', location.pathname);
}
const capability = sessionStorage.getItem('swss-capability') || '';
let state, inspected, captured = [], splitOperation, paragraphDirty = false;
let selected = new Set(), preview, busy = false;
let activeView = 'map', inspectorReturn, inspectorReturnRecord, mapProjection, mapZoom = 1;

function closeRail() {
  document.body.classList.remove('rail-open'); $('rail-toggle').setAttribute('aria-expanded','false');
}
function syncInspectorAccess() {
  const overlay=!$('inspector').hidden && window.innerWidth<=1200;
  document.querySelector('.app').inert=overlay;
  document.querySelector('.topbar').inert=overlay;
  if(overlay) { $('inspector').setAttribute('role','dialog'); $('inspector').setAttribute('aria-modal','true'); }
  else { $('inspector').removeAttribute('role'); $('inspector').removeAttribute('aria-modal'); }
}
function setView(view, focus=false) {
  activeView = view;
  const linear = document.body.classList.contains('linear');
  for (const panel of document.querySelectorAll('[data-panel]')) panel.hidden = linear ? panel.dataset.panel === 'map'
    : panel.dataset.panel !== view && !(view==='account' && panel.dataset.panel==='concepts');
  for (const control of document.querySelectorAll('.rail [data-view]')) {
    if (control.dataset.view === view) control.setAttribute('aria-current','page'); else control.removeAttribute('aria-current');
  }
  closeRail();
  if (state && !linear && view === 'map') drawMap();
  if (focus) { $('title').focus(); window.scrollTo({top:0,behavior:'instant'}); }
}
function drawMap() {
  mapProjection = renderMap($('map-canvas'), state, {
    onConcept:id=>run(()=>openConcept(id)),
    onInspect:(id,revision)=>run(()=>inspect(id,revision)),
    onAccount:()=>{if(!busy) {closeInspector(); setView('account',true);}}
  });
  $('map-count').textContent = mapProjection.summary;
  const svg = $('map-canvas').querySelector('svg');
  const hint = node('span','Drag empty space to pan. Fit shows the full map.','map-pan-hint');
  $('map-canvas').querySelector('.map-scope-note').append(hint);
  mapProjection.panHint = hint;
  svg.setAttribute('aria-description','When zoomed, drag empty space to pan. Keyboard focus keeps each node in view. Fit shows the full map.');
  let drag;
  svg.addEventListener('pointerdown',event=>{
    if(mapZoom<=1 || event.button!==0 || event.target.closest('.map-node')) return;
    const scale=svg.getScreenCTM(); if(!scale?.a || !scale?.d) return;
    drag={id:event.pointerId,x:event.clientX,y:event.clientY,scaleX:scale.a,scaleY:scale.d,
      offsetX:mapProjection.viewport.x,offsetY:mapProjection.viewport.y};
    svg.setPointerCapture(event.pointerId); svg.classList.add('is-panning'); event.preventDefault();
  });
  svg.addEventListener('pointermove',event=>{
    if(!drag || drag.id!==event.pointerId) return;
    zoomMap({panX:drag.offsetX+(drag.x-event.clientX)/drag.scaleX,
      panY:drag.offsetY+(drag.y-event.clientY)/drag.scaleY});
  });
  const endDrag=()=>{drag=undefined; svg.classList.remove('is-panning');};
  svg.addEventListener('pointerup',endDrag); svg.addEventListener('pointercancel',endDrag);
  svg.addEventListener('lostpointercapture',endDrag);
  svg.addEventListener('focusin',event=>{
    const target=event.target.closest('.map-node');
    if(mapZoom>1 && target) zoomMap({focus:target.getAttribute('data-record-id')});
  });
  mapZoom = 1;
  zoomMap(0);
  if(busy) for(const control of svg.querySelectorAll('[role=button]')) control.setAttribute('aria-disabled','true');
}
function zoomMap(change) {
  if (!mapProjection) return;
  const previous=mapProjection.viewport || {x:0,y:0,width:mapProjection.width,height:mapProjection.height};
  if(typeof change==='number') mapZoom = Math.max(1, Math.min(2, change === 0 ? 1 : mapZoom + change));
  const {width,height} = mapProjection, w=width/mapZoom, h=height/mapZoom;
  let x=previous.x+(previous.width-w)/2, y=previous.y+(previous.height-h)/2;
  if(change===0) {x=0;y=0;}
  if(typeof change==='object' && 'panX' in change) {x=change.panX;y=change.panY;}
  const focusId=typeof change==='object'?change.focus:change!==0?document.activeElement?.closest('.map-node')?.getAttribute('data-record-id'):null;
  const focused=focusId && mapProjection.nodes.find(item=>item.id===focusId);
  if(focused) {
    if(focused.x<x+12) x=focused.x-12;
    if(focused.x+focused.width>x+w-12) x=focused.x+focused.width+12-w;
    if(focused.y<y+12) y=focused.y-12;
    if(focused.y+focused.height>y+h-12) y=focused.y+focused.height+12-h;
  }
  x=Math.max(0,Math.min(width-w,x)); y=Math.max(0,Math.min(height-h,y));
  mapProjection.viewport={x,y,width:w,height:h};
  const svg=$('map-canvas').querySelector('svg');
  svg.setAttribute('viewBox',`${x} ${y} ${w} ${h}`); svg.classList.toggle('is-zoomed',mapZoom>1);
  mapProjection.panHint.hidden=mapZoom<=1;
  $('map-zoom-out').disabled=mapZoom<=1; $('map-zoom-in').disabled=mapZoom>=2;
}
async function openConcept(id) {
  requireAccepted(await command('concept', {concept_id:id})); selected.clear(); closeInspector();
  await refresh(); setView('map',true); message('Opened the concept account with its source scopes.');
}

function node(tag, text, className) {
  const result = document.createElement(tag);
  if (text !== undefined) result.textContent = text;
  if (className) result.className = className;
  return result;
}
function button(text, action) {
  const result = node('button', text);
  result.type = 'button'; result.addEventListener('click', () => run(action));
  if(busy) {result.dataset.busyDisabled='true'; result.disabled=true;}
  return result;
}
function message(text, error=false) { $('notice').textContent = text; $('notice').classList.toggle('error', error); }
async function api(path, data) {
  const response = await fetch(path, {method: data === undefined ? 'GET' : 'POST',
    headers: {'X-SWSS-Capability': capability, ...(data === undefined ? {} : {'Content-Type': 'application/json'})},
    ...(data === undefined ? {} : {body: JSON.stringify(data)})});
  if (!response.ok) { const error = await response.json(); throw new Error(error.error || 'Local request failed'); }
  return response;
}
async function command(name, data={}) {
  return (await api('/api/command', {command: name, ...data})).json();
}
async function run(action) {
  if (busy) return;
  busy = true; document.body.setAttribute('aria-busy', 'true'); holdButtons();
  try { await action(); } catch (error) { message(error.message, true); }
  finally {
    busy = false; document.body.removeAttribute('aria-busy');
    for(const control of document.querySelectorAll('button[data-busy-disabled]')) {control.disabled=false; delete control.dataset.busyDisabled;}
    for(const control of document.querySelectorAll('.map-node[aria-disabled]')) control.removeAttribute('aria-disabled');
    if(state?.model) {
      $('separate').disabled=memberRecords(state.model,state.members || state.assertions).length<2;
      $('integrate').disabled=!captured.length || state.provider.kind==='unconfigured' || !memberRecords(state.model,state.members || state.assertions).length;
      $('new-question').disabled=!captured.length;
      $('map-zoom-out').disabled=mapZoom<=1; $('map-zoom-in').disabled=mapZoom>=2;
    }
  }
}
function holdButtons() {
  for(const control of document.querySelectorAll('button')) if(!control.disabled) {control.dataset.busyDisabled='true'; control.disabled=true;}
  for(const control of document.querySelectorAll('.map-node')) control.setAttribute('aria-disabled','true');
}
function requireAccepted(result) {
  if (result.status !== 'accepted') throw new Error(result.reason || 'Operation ' + result.status + '; your intent and current account are retained.');
  return result;
}
async function refresh() {
  state = await (await api('/api/state')).json();
  render();
}
function fillSelect(id, records) {
  const select = $(id), previous = select.value; select.replaceChildren();
  for (const r of records) { const option = node('option', r.data.label || r.data.text?.slice(0, 85) || r.id); option.value = r.id; select.append(option); }
  if ([...select.options].some(o => o.value === previous)) select.value = previous;
}
function render() {
  const model = state.model;
  if (!model) { message('No authorized saved account is available. Initialize or restore a private world.', true); return; }
  $('title').textContent = model.data.title; $('question').textContent = model.data.question;
  $('version').textContent = 'revision ' + model.revision.slice(0, 12);
  $('origin').textContent = accountLabel(model, state.generation_provider || state.provider);
  $('route-label').textContent = describeRoute(model, state.scene);
  $('saved-account').replaceChildren();
  for(const saved of state.models) {const option=node('option',saved.title); option.value=saved.id; $('saved-account').append(option);}
  $('saved-account').value=model.id;
  $('adopt').hidden = !state.freshness.changed;
  $('spans').replaceChildren();
  const remaining = node('details'); remaining.append(node('summary','Expand the remaining connected account'));
  for (const [index, span] of model.data.spans.entries()) {
    const article = node('article', undefined, 'account-span'); article.append(node('p', span.text));
    article.append(button('Inspect exact bindings · ' + span.status, async () => {
      if (!span.bindings.length) return;
      const record = (state.members || state.assertions).find(a => span.bindings.includes(a.revision));
      if (record) await inspect(record.id, record.revision);
      else {
        const bound = await (await api('/api/inspect?id=' + encodeURIComponent(model.id) + '&revision=' + encodeURIComponent(model.revision))).json();
        const target = bound.related.find(r => span.bindings.includes(r.revision));
        if (target) await inspect(target.id, target.revision);
      }
    }));
    if(model.id==='model:mc-program' && index>=3) remaining.append(article); else $('spans').append(article);
  }
  if(remaining.children.length>1) $('spans').append(remaining);
  $('actions').replaceChildren(...model.data.next_actions.slice(0, 2).map(text => node('p', 'Next: ' + text)));
  $('concepts').replaceChildren();
  const primary = state.concepts.filter(c => c.data.members.length);
  for (const concept of primary) {
    const card = button('', () => openConcept(concept.id));
    card.className = 'concept-card'; card.append(node('strong', concept.data.label),
      node('span', concept.data.question, 'summary'), node('span', 'Open account', 'arrow'));
    $('concepts').append(card);
  }
  // The curator collection stays progressively accessible without a 40-node home screen.
  const curator = state.concepts.filter(c => !c.data.members.length);
  if (curator.length) {
    const details = node('details'); details.append(node('summary', 'Ancestry curator concepts · exact imported records'));
    const select = node('select'); select.setAttribute('aria-label', 'Curator concept');
    for (const c of curator) { const option = node('option', c.data.label); option.value=c.id; select.append(option); }
    details.append(select, button('Inspect curator record', () => inspect(select.value))); $('concepts').append(details);
  }
  $('meanings').replaceChildren();
  const meanings = memberRecords(model, state.members || state.assertions);
  $('meaning-filters').hidden=!meanings.length;
  for(const [id,key,label] of [['role-filter','role','All authorized source roles'],['repository-filter','repository','All authorized repositories']]) {
    const select=$(id), prior=select.value; select.replaceChildren(); const all=node('option',label); all.value=''; select.append(all);
    const values=[...new Set(meanings.map(m=>key==='role'?m.data.role:m.data.scope?.repository_id||'captured note / fixture'))];
    for(const value of values) {const option=node('option',state.repository_labels?.[value] || value); option.value=value; select.append(option);}
    if(values.includes(prior)) select.value=prior;
  }
  $('member-count').textContent = meanings.length ? meanings.length + ' attributed members' : 'Open a concept to compare its attributed members';
  for (const meaning of meanings) {
    const row = node('div', undefined, 'meaning'), checkbox = node('input'); checkbox.type='checkbox';
    row.dataset.role=meaning.data.role; row.dataset.repository=meaning.data.scope?.repository_id||'captured note / fixture';
    checkbox.checked=selected.has(meaning.id); checkbox.setAttribute('aria-label', 'Select meaning: ' + meaning.data.text.slice(0, 70));
    checkbox.addEventListener('change', () => {checkbox.checked ? selected.add(meaning.id) : selected.delete(meaning.id); preview=null; $('split-preview').hidden=true;});
    const text = node('div', meaning.data.text, 'text'); text.append(node('small', meaning.data.status + ' · ' + meaning.data.role));
    row.append(checkbox, text, button('Inspect', () => inspect(meaning.id, meaning.revision))); $('meanings').append(row);
  }
  filterMeanings();
  $('separate').disabled = meanings.length < 2;
  $('distinctions').replaceChildren(...model.data.distinctions.map(d => node('p', d.text, 'distinction')));
  $('provider').textContent = state.provider.kind === 'scripted_test_double' ? 'SCRIPTED TEST DOUBLE: attributed excerpt assembly. This does not establish useful live synthesis.'
    : state.provider.kind === 'unconfigured' ? 'Integration needs a configured provider. Explicit --scripted starts the visible test double.' : 'Configured provider: ' + (state.provider.name || state.provider.kind);
  $('integrate').disabled = !captured.length || state.provider.kind === 'unconfigured' || !meanings.length;
  $('new-question').disabled=!captured.length;
  if (!paragraphDirty) $('author-text').value = state.author_artifacts.find(a => a.id === 'author:paragraph')?.data.text || '';
  fillSelect('bridge-source', state.concepts); fillSelect('bridge-target', state.concepts); fillSelect('attachment-member', meanings);
  $('attachments').replaceChildren(...state.attachments.map(a => node('p', a.data.target_kind + ' → ' + a.data.target + ': ' + a.data.text, 'muted')));
  $('bridges').replaceChildren(...state.bridges.filter(b => b.data.text).map(b => {
    const item = node('p', b.data.text + ' · candidate; no equivalence or theorem transfer', 'muted');
    item.append(button('Inspect bridge', () => inspect(b.id))); return item;
  }));
  $('coverage').textContent = 'Coverage: ' + state.coverage.map(c => typeof c.data.coverage === 'string' ? c.data.coverage : JSON.stringify(c.data.coverage)).join(' · ');
  if(state.refresh_status?.length) $('coverage').textContent += ' · Repository refresh: new versions are retained; candidate placement and prior uses need the recorded impact review.';
  if (state.scene?.data.selected && !inspected && !state.freshness.changed) {
    $('route-label').textContent += ' · resume ' + state.scene.data.next_start;
  }
  setView(activeView);
  if(busy) holdButtons();
}
async function inspect(id, revision) {
  if ($('inspector').hidden) {
    inspectorReturn = document.activeElement;
    inspectorReturnRecord = inspectorReturn?.getAttribute('data-record-id');
  }
  const query = new URLSearchParams({id, ...(revision ? {revision} : {})});
  inspected = await (await api('/api/inspect?' + query)).json();
  const item = inspected.record, presentation = exactPresentation(item);
  $('inspection').replaceChildren(node('h3', item.data.label || (item.data.role || item.type).replaceAll('_',' ')), node('p', presentation.status + ' · revision ' + presentation.revision.slice(0,12), 'muted'));
  if (typeof item.data.text === 'string') $('inspection').append(node('div', presentation.text, 'exact'));
  else if (item.type==='concept') {
    const legacy = item.data.facets?.legacy;
    if (legacy) {
      for (const [key,label] of [['plain','Plain meaning'],['carry','What carries forward'],['boundary','Boundary']]) {
        if (typeof legacy[key]==='string') { const block=node('section',undefined,'inspection-block'); block.append(node('h4',label),node('p',legacy[key])); $('inspection').append(block); }
      }
      $('inspection').append(node('p','Curator account · cited external literature has not been independently inspected.','muted'));
    } else {
      $('inspection').append(node('p',item.data.question,'exact'),node('p',item.data.members.length+' scoped members. This concept organizes readings; it grants no equivalence or support.','muted'));
    }
  } else {
    $('inspection').append(node('p',item.data.question || item.data.relation || 'The complete saved record is available in technical details.','exact'));
  }
  const metadata = {id:item.id, revision:presentation.revision, scope:item.data.scope, qualifiers:item.data.qualifiers, anchor:item.data.anchor, parents:item.parents,
                    refs:item.refs, author:item.actor, access:item.access, data:item.data.text ? undefined : item.data};
  const technical = node('details'); technical.append(node('summary','Technical details'), node('pre', JSON.stringify(metadata,null,2))); $('inspection').append(technical);
  for (const related of inspected.related) {
    const details = node('details'); details.append(node('summary', related.type + ' · ' + (related.data.origin || related.data.label || related.id)));
    if (related.type==='source') details.append(node('div', related.data.text, 'exact'), node('pre', JSON.stringify({revision:related.revision,
      origin:related.data.origin, inspected_extent:related.data.inspected_extent, metadata:related.data.metadata, lineage:related.data.lineage},null,2)));
    else details.append(node('pre', JSON.stringify(related.data,null,2)));
    details.append(button('Inspect exact record', () => inspect(related.id, related.revision))); $('inspection').append(details);
  }
  $('correction').hidden = item.type!=='assertion'; $('correct-text').value = item.data.text || ''; $('correct-reason').value='';
  $('correction-diff').textContent='This changes one assertion to user intended meaning. Original source wording remains at its immutable revision.';
  $('inspector').hidden=false; $('back').hidden=false;
  document.body.classList.add('inspector-open');
  syncInspectorAccess();
  if (activeView==='map' && !document.body.classList.contains('linear')) drawMap();
  if (!state.freshness.changed) requireAccepted(await command('scene', {model_id:state.model.id, selected:item.id,
    model_revision:state.model.revision,selected_revision:item.revision,
    route:['whole',state.model.id,item.id], next_start:'Inspect exact source scope'}));
  $('inspector').scrollTop=0; $('inspector-title').setAttribute('tabindex','-1'); $('inspector-title').focus();
}
function closeInspector() {
  $('inspector').hidden=true; $('back').hidden=true; inspected=undefined; document.body.classList.remove('inspector-open');
  syncInspectorAccess();
  if (state && activeView==='map' && !document.body.classList.contains('linear')) drawMap();
}
function filterMeanings() {
  for(const row of $('meanings').children) row.hidden=($('role-filter').value && row.dataset.role!==$('role-filter').value)
    || ($('repository-filter').value && row.dataset.repository!==$('repository-filter').value);
}
$('role-filter').onchange=$('repository-filter').onchange=filterMeanings;
$('back').onclick=$('close-inspector').onclick=() => {
  closeInspector();
  const mapReturn=inspectorReturnRecord && [...document.querySelectorAll('[data-record-id]')].find(element=>element.getAttribute('data-record-id')===inspectorReturnRecord);
  if(mapReturn && mapReturn.getClientRects().length) mapReturn.focus();
  else if(inspectorReturn?.isConnected && inspectorReturn.getClientRects().length) inspectorReturn.focus(); else $('title').focus();
};
async function whole() {
  const model=state.models.find(m=>m.id==='model:mc-program') || state.models[0];
  requireAccepted(await command('scene', {model_id:model.id,route:['whole'],selected:null,next_start:'Explore the connected questions'}));
  selected.clear(); closeInspector(); await refresh(); setView('map',true); message('Whole picture restored.');
}
$('whole').onclick=() => run(whole);
$('open-saved').onclick=() => run(async () => {
  const model=state.models.find(m=>m.id===$('saved-account').value); if(!model) throw new Error('Selected saved account unavailable.');
  const same=state.scene?.data.model_id===model.id, selectedItem=same?state.scene.data.selected:null;
  requireAccepted(await command('scene',{model_id:model.id,model_revision:model.revision,
    selected:typeof selectedItem==='object'?selectedItem?.id:selectedItem,
    ...(typeof selectedItem==='object' && selectedItem?{selected_revision:selectedItem.revision}:{}),
    route:same?state.scene.data.route:['whole',model.id],next_start:same?state.scene.data.next_start:'Continue this saved account'}));
  selected.clear(); closeInspector(); await refresh(); setView('map',true); message('Restored the selected saved account revision.');
});
$('home').onclick=event => {event.preventDefault(); run(whole);};
$('linear').onclick=() => {const on=document.body.classList.toggle('linear'); $('linear').setAttribute('aria-pressed', String(on)); setView(activeView);};
for(const control of document.querySelectorAll('[data-view]')) control.onclick=()=>{
  closeInspector(); document.body.classList.remove('linear'); $('linear').setAttribute('aria-pressed','false'); setView(control.dataset.view,true);
};
$('rail-toggle').onclick=()=>{const open=document.body.classList.toggle('rail-open'); $('rail-toggle').setAttribute('aria-expanded',String(open));};
document.addEventListener('keydown',event=>{
  if(event.key==='Escape') {if(!$('inspector').hidden) $('close-inspector').click(); else {closeRail(); $('rail-toggle').focus();}}
  if(event.key==='Tab' && !event.ctrlKey && !event.metaKey && !event.altKey && $('inspector').getAttribute('aria-modal')==='true') {
    const controls=[...$('inspector').querySelectorAll('button:not(:disabled),input:not(:disabled),textarea:not(:disabled),select:not(:disabled),summary,a[href],[tabindex="0"]')].filter(element=>{
      if(!element.getClientRects().length || getComputedStyle(element).visibility==='hidden') return false;
      // Chromium can retain rectangles for controls inside collapsed details.
      for(let parent=element.parentElement;parent && parent!==$('inspector');parent=parent.parentElement) {
        if(parent.tagName==='DETAILS' && !parent.open && parent.querySelector('summary')!==element) return false;
      }
      return true;
    });
    const index=controls.indexOf(document.activeElement);
    event.preventDefault();
    if(controls.length) controls[index<0 ? (event.shiftKey?controls.length-1:0) : (index+(event.shiftKey?-1:1)+controls.length)%controls.length].focus();
    else $('inspector-title').focus();
  }
});
$('main').addEventListener('pointerdown',closeRail);
document.querySelector('.skip').onclick=event=>{event.preventDefault(); setView('account'); $('account').focus();};
$('map-zoom-in').onclick=()=>zoomMap(.25); $('map-zoom-out').onclick=()=>zoomMap(-.25); $('map-fit').onclick=()=>zoomMap(0);
let resizeTimer;
window.addEventListener('resize',()=>{syncInspectorAccess(); clearTimeout(resizeTimer); resizeTimer=setTimeout(()=>{if(state && activeView==='map' && !document.body.classList.contains('linear')) drawMap();},100);});
$('adopt').onclick=() => run(async () => {requireAccepted(await command('scene',{model_id:state.model.id,route:state.scene?.data.route,
  selected:state.scene?.data.selected,next_start:state.scene?.data.next_start})); await refresh(); message('Adopted the current authorized revision.');});
$('capture').onclick=() => run(async () => {
  const result=requireAccepted(await command('capture',{text:$('capture-text').value,origin:$('capture-origin').value}));
  captured.push(result.assertion_id); $('capture-result').textContent='Preserved input as a candidate source assertion. Ready for this question.';
  await refresh(); message('Source bytes and origin captured.');
});
$('integrate').onclick=() => run(async () => {
  message('Integrating authorized meanings into the active question…');
  requireAccepted(await command('integrate',{model_id:state.model.id,expected_revision:state.model.revision,
    assertion_ids:captured,question:state.model.data.question})); captured=[]; selected.clear();
  await refresh(); message('Saved a new candidate account. Inspect the exact bindings and retained distinctions.');
});
$('new-question').onclick=() => run(async () => {
  requireAccepted(await command('new_question',{assertion_ids:captured,question:$('new-question-text').value,title:$('new-question-title').value}));
  captured=[]; selected.clear(); closeInspector(); await refresh();
  setView('map',true); message('Opened a separate captured question. Its source wording retains its own scope.');
});
$('author-text').oninput=() => {paragraphDirty=true; $('author-status').textContent='Unsaved wording';};
$('author-save').onclick=() => run(async () => {
  requireAccepted(await command('author',{text:$('author-text').value})); paragraphDirty=false;
  $('author-status').textContent='Exact paragraph saved'; message('Your exact paragraph is saved independently of this account.');
});
$('separate').onclick=() => run(async () => {
  if (!selected.size) throw new Error('Select the meaning or meanings to separate.');
  const container=$('split-preview'); container.replaceChildren(node('h3','Separate these meanings'));
  const label=node('label','Scoped correction reason'), input=node('textarea'); input.id='split-reason'; input.rows=3; label.append(input);
  container.append(label,node('p','Scope: this model, this question, and these selected meanings. The shared parent stays available.','muted'),
    button('Preview exact separation',async () => {
      preview={model_id:state.model.id,expected_revision:state.model.revision,members:[...selected],reason:input.value};
      const result=await command('split_preview',preview);
      if(result.status!=='preview') throw new Error('The selected revision changed; refresh before applying.');
      container.querySelector('.receipt')?.remove(); container.append(node('pre',JSON.stringify(result,null,2),'receipt'));
      container.querySelector('.apply-split')?.remove();
      const apply=button('Apply this separation',async () => {
        const result=requireAccepted(await command('split',preview)); splitOperation=result.operation_id;
        selected.clear(); container.hidden=true; $('undo').hidden=false; await refresh();
        message('Separated meanings; shared parent and scoped attachment targets retained.');
      }); apply.className='apply-split primary'; container.append(apply);
    })); container.hidden=false; input.focus();
});
$('undo').onclick=() => run(async () => {requireAccepted(await command('undo',{split_operation_id:splitOperation})); $('undo').hidden=true;
  await refresh(); message('This separation was compensated. Later contributions and authored wording are preserved.');});
$('correct-text').oninput=() => {$('correction-diff').textContent='Before: '+(inspected?.record.data.text||'')+'\nAfter: '+$('correct-text').value;};
$('correct-apply').onclick=() => run(async () => {
  const original=inspected.record;
  requireAccepted(await command('correct',{assertion_id:original.id,expected_revision:original.revision,text:$('correct-text').value,reason:$('correct-reason').value}));
  await refresh(); await inspect(original.id); message('Specific author meaning recorded; this does not approve scientific support.');
});
$('bridge-save').onclick=() => run(async () => {requireAccepted(await command('bridge',{source_id:$('bridge-source').value,target_id:$('bridge-target').value,
  text:$('bridge-text').value,preserved:$('bridge-preserved').value,differences:$('bridge-differences').value})); await refresh(); message('Candidate bridge saved with differences and prohibited transfers.');});
$('attachment-save').onclick=() => run(async () => {
  const kind=$('attachment-kind').value;
  requireAccepted(await command('attachment',{target_kind:kind,target:kind==='member'?$('attachment-member').value:state.model.revision,text:$('attachment-text').value}));
  await refresh(); message('Exact scoped note preserved.');
});
$('evaluate').onclick=() => run(async () => {
  const result=await command('evaluate',taskChoice($('witness-choice').value,$('task-mode').value));
  $('task-result').replaceChildren(node('p',(result.hypothetical?'Hypothetical branch · ':'Checked use · ')+result.answer+' · '+result.qualification,'distinction'),
    node('pre',JSON.stringify(result,null,2),'receipt'));
  message('Finite task receipt saved. Source corpus coverage remains separately qualified.');
});
$('export').onclick=() => run(async () => {
  const response=await api('/api/export',{}), url=URL.createObjectURL(await response.blob()), link=node('a');
  link.href=url; link.download='research-world-private.zip'; document.body.append(link); link.click(); link.remove(); setTimeout(()=>URL.revokeObjectURL(url),5000);
  $('exchange-result').textContent='Complete authorized private restoration package exported.';
});
$('import').onclick=() => run(async () => {
  const file=$('import-file').files[0]; if(!file) throw new Error('Select a private restoration package.');
  if(file.size>5*1024*1024) throw new Error('Browser import supports packages up to 5 MiB; use the CLI for larger packages.');
  const bytes=new Uint8Array(await file.arrayBuffer()); let binary=''; for(let i=0;i<bytes.length;i+=32768) binary+=String.fromCharCode(...bytes.subarray(i,i+32768));
  const result=await (await api('/api/import',{package:btoa(binary)})).json();
  $('exchange-result').textContent='Restored isolated world '+result.restore_id+'. The active world is preserved. Open the restored directory with the CLI.';
});
run(async () => {
  if(!capability) throw new Error('Open the private workspace URL printed by the local server. It supplies this browser’s session capability.');
  await refresh(); message(state.freshness.changed?'A newer revision is available. Your selected saved account remains pinned until you adopt it.':
    'Restored your saved question. '+(state.scene?.data.next_start || 'Explore a concept and its source scopes.'));
  const saved = state.scene?.data.selected;
  if (saved && typeof saved === 'object' && state.scene.data.route.length >= 3) await inspect(saved.id, saved.revision);
});
