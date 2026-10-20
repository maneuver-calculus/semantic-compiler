/* Pure, deterministic research-world projections and a finite witness fixture. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.SWSSCore=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
function admission(events){const out={};for(const event of events||[])if(event.source)out[event.source]=event.active!==false;return out;}
function status(node,data,state={}){
 if(node.kind==='target')return {label:'Research target',code:'target'};
 const live=admission(state.events);const cutoff=state.cutoff??2026;
 const eligible=(node.sources||[]).filter(id=>data.sources[id]&&data.sources[id].year<=cutoff);
 const active=eligible.filter(id=>live[id]!==false);
 if(eligible.length&&active.length===0)return {label:'Support withdrawn',code:'unsupported'};
 if(!eligible.length&&(node.sources||[]).length)return {label:'Outside time scope',code:'outscope'};
 if(node.kind==='hypothesis')return {label:'Open question',code:'hypothesis'};
 if(node.kind==='synthesis')return {label:'Conceptual synthesis',code:'synthesis'};
 if(node.kind==='specification')return {label:'MC specification',code:'specification'};
 return {label:active.length<eligible.length?'Partially supported':'Source-backed',code:active.length<eligible.length?'partial':'literature'};
}
function neighbors(data,id){return [...new Set(data.edges.filter(e=>e.from===id||e.to===id).map(e=>e.from===id?e.to:e.from))];}
function project(data,state={}){
 const cutoff=state.cutoff??2026,lens=state.lens||'overview';
 const eligible=data.nodes.filter(n=>n.id==='target'||n.year<=cutoff);
 let chosen;
 if(state.focus){let ids=new Set([state.focus]);for(let d=0;d<(state.depth||1);d++){const next=new Set(ids);for(const id of ids)neighbors(data,id).forEach(i=>next.add(i));ids=next;}chosen=eligible.filter(n=>ids.has(n.id));}
 else if(state.branch)chosen=eligible.filter(n=>n.group===state.branch||n.id==='target');
 else if(lens==='all'||lens==='overview')chosen=eligible;
 else chosen=eligible.filter(n=>n.id==='target'||(n.lenses||[]).includes(lens));
 const ids=new Set(chosen.map(n=>n.id));
 return {nodes:chosen.map(n=>({...n,status:status(n,data,state)})),edges:data.edges.filter(e=>ids.has(e.from)&&ids.has(e.to)),groups:data.groups.filter(g=>g.id!=='mc').map(g=>({...g,members:chosen.filter(n=>n.group===g.id).map(n=>n.id)})).filter(g=>g.members.length)};
}
function evaluateWitness(input={}){
 const q=input.query||'activity',mode=input.resolution||'coarse';
 const facts=[{id:'read',subject:'P42',predicate:'Read',object:'F7'},{id:'connect',subject:input.sameProcess?'P42':'P43',predicate:'Connect',object:'E9'}];
 if(input.transfer)facts.push({id:'transfer',subject:'F7',predicate:'ContentObservedAt',object:'E9'});
 const admitted=input.trusted===false?[]:facts;
 const reads=admitted.filter(f=>f.predicate==='Read'),connections=admitted.filter(f=>f.predicate==='Connect');
 const bindings=reads.filter(r=>connections.some(c=>c.subject===r.subject)).map(r=>r.subject);
 const hasActivity=reads.length>0&&connections.length>0,hasTransfer=admitted.some(f=>f.predicate==='ContentObservedAt');
 let reference='unknown';
 if(admitted.length){if(q==='activity')reference=hasActivity?'supported':'unknown';else if(q==='same')reference=bindings.length?'supported':'no-witness';else if(q==='transfer')reference=hasTransfer?'supported':'unknown';}
 let view=reference,missing='None for this query in the finite fixture.';
 if(mode==='coarse'&&q==='same'&&hasActivity){view='unknown';missing='The coarse view discarded the identity binding between read and connect.';}
 if(mode==='coarse'&&q==='transfer'&&hasTransfer){view='unknown';missing='The coarse activity view does not carry the direct content-transfer record.';}
 if(mode==='unsafe'&&hasActivity){view='supported';if(q==='same'&&!bindings.length)missing='Two separate existential witnesses were incorrectly treated as one.';else if(q==='transfer'&&!hasTransfer)missing='A read and connection were incorrectly promoted into content transfer.';}
 if(input.trusted===false)missing='The source is not admitted. No conclusion is supported by these records.';
 if(q==='transfer'&&!hasTransfer&&input.trusted!==false&&mode!=='unsafe')missing='Direct evidence of file-content transmission is absent. Even one shared process is not enough.';
 const contract=view===reference?'exact':view==='unknown'?'conservative':'violated';
 return {facts,admitted,bindings,reference,view,contract,missing,query:q,resolution:mode};
}
return {admission,status,neighbors,project,evaluateWitness};
});
