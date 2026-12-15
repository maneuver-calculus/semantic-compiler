// One scoped graph per snapshot selection. No DOM or evidence parsing here.
const NavigatorEngine = (() => {
  const unique = a => [...new Set(a)];
  const lenses = {
    mapping: {name:'Maneuver mapping', label:'Mapped catalog entries', unit:'entries'},
    variants: {name:'Implementation variants', label:'Variant descriptions and distinct implementations', unit:'memberships'},
    observe: {name:'Observability', label:'Available telemetry', hit:r=>r.available, gap:r=>r.telemetryGap},
    detect: {name:'Detection coverage', label:'Mapped rule', hit:r=>r.rules.length, gap:r=>r.ruleGap},
    robust: {name:'Detection robustness', label:'Rule assessed at level 4 or 5', hit:r=>r.rules.some(x=>x.robustness>=4),
             known:r=>r.rules.some(x=>x.robustness)},
    validate: {name:'Validation', label:'Recorded result, any outcome', hit:r=>r.validations.length},
    chain: {name:'Maneuver chains', label:'On explicit path', hit:r=>r.chains.length}
  };
  function project(data, chosen, platform, environment, chain) {
    const {index:{rows,tactics},facts:{records,links,identities}}=data;
    const inScope=r=>(!platform || !r.platforms?.length || r.platforms.includes(platform)) &&
                      (!r.environment || r.environment===environment);
    const direct=new Map(), children=new Map(), columns=new Map(), related=new Map();
    for(const tactic of Object.keys(tactics)) columns.set(tactic,[]);
    for(const [id,t] of Object.entries(rows)){
      const map=data.versions[id]?.[chosen[id]];
      const state=map?(!map.reviewed?'partial':map.counts.unplaced?'unresolved':'complete'):(t.empty?'empty':'missing');
      direct.set(id,{id,scope:inScope(t),map,state,items:[],total:0});
      if(t.parent){
        if(!children.has(t.parent)) children.set(t.parent,[]);
        children.get(t.parent).push(id);
      } else for(const tactic of t.tactics) columns.get(tactic).push(id);
    }
    function relate(group,key,tid){
      if(!key) return;
      const k=group+key;
      if(!related.has(k)) related.set(k,new Set());
      related.get(k).add(tid);
    }
    // A maneuver can participate in several sequences with different restrictions.
    const placements=new Map();
    const chainSteps=c=>c.steps.map(m=>[...placements.get(c.id)?.get(m)||[]]);
    for(const [key,item] of Object.entries(records.implementations)){
      const entry=direct.get(item.technique);
      entry.total++;
      if(!entry.scope || !inScope(item)) continue;
      // Intersect every edge on one platform before taking the identity union.
      const slices=[];
      for(const os of rows[item.technique].platforms){
        if((platform && os!==platform) || (item.platforms?.length && !item.platforms.includes(os)))continue;
        const get=kind=>(links[key][kind]||[]).map(id=>records[kind][id])
          .filter(r=>inScope(r) && (!r.platforms?.length || r.platforms.includes(os)));
        const observables=get('observables'), obs=new Set(observables.map(o=>o.id));
        const spanning=r=>r.spans?.includes(item.maneuver) &&
          observables.some(o=>o.spans?.includes(item.maneuver) && r.observables.includes(o.id));
        const rules=get('rules').filter(r=>r.implementations?.includes(key) || spanning(r));
        const telemetry=get('telemetry').filter(t=>!t.observable || obs.has(t.observable));
        const gaps=get('gaps');
        const available=telemetry.some(t=>t.status==='available');
        const negative=telemetry.filter(t=>t.status==='unavailable');
        const telemetryGap=gaps.some(g=>g.kind==='telemetry') ||
          negative.some(t=>!t.observable) ||
          (obs.size>0 && [...obs].every(o=>negative.some(t=>t.observable===o)));
        const conflict=available && (telemetryGap || negative.some(t=>
          telemetry.some(v=>v.status==='available' && v.observable===t.observable)));
        slices.push({os,observables,rules,telemetry,gaps,available,telemetryGap,conflict,
          spanning:rules.filter(spanning),groundings:get('groundings'),
          validations:get('validations').filter(v=>rules.some(r=>r.id===v.rule)),
          chains:get('chains').filter(c=>!chain || c.id===chain)});
      }
      if(!slices.length)continue;
      const combine=k=>unique(slices.flatMap(s=>s[k]));
      const observables=combine('observables'),spans=combine('spanning');
      for(const c of combine('chains')){
        if(!placements.has(c.id)) placements.set(c.id,new Map());
        const steps=placements.get(c.id);
        if(!steps.has(item.maneuver)) steps.set(item.maneuver,new Set());
        steps.get(item.maneuver).add(item.technique);
      }
      const conflict=slices.some(s=>s.conflict);
      entry.items.push({key,item,identity:identities[key],observables,spans,band:spans.length>0,
        rules:combine('rules'),telemetry:combine('telemetry'),validations:combine('validations'),
        gaps:combine('gaps'),chains:combine('chains'),groundings:combine('groundings'),
        available:slices.some(s=>s.available && !s.conflict),conflict,
        availability:slices.map(s=>({platform:s.os,available:s.available,gap:s.telemetryGap,conflict:s.conflict,
          rule:s.rules.length>0,ruleGap:s.gaps.some(g=>g.kind==='rule')})),
        ruleGap:combine('gaps').some(g=>g.kind==='rule'),
        telemetryGap:slices.every(s=>s.telemetryGap && !s.conflict)});
      relate('m',item.maneuver,item.technique);
      for(const o of observables) relate('o',o.id,item.technique);
    }
    for(const d of direct.values()) if(d.total && !d.items.length) d.scope=false;
    const family=id=>[id,...children.get(id)||[]];
    function pool(ids) {
      const entries=unique(ids).map(id=>direct.get(id)).filter(d=>d.scope);
      const mapped=entries.filter(d=>d.map), groups=new Map();
      for(const d of entries) for(const r of d.items){
        if(!groups.has(r.identity)) groups.set(r.identity,[]);
        groups.get(r.identity).push(r);
      }
      const sum=f=>mapped.reduce((n,d)=>n+f(d.map),0);
      return {ids,entries,mapped,groups,cores:sum(m=>m.cores.length),variants:sum(m=>m.variants),
        memberships:sum(m=>m.counts.memberships),procedures:sum(m=>m.counts.procedures),
        band:[...groups.values()].filter(items=>items.some(r=>r.band)).length};
    }
    const cells=new Map(),headers=new Map();
    for(const id of direct.keys()) cells.set(id,pool(family(id)));
    for(const [t,parents] of columns) headers.set(t,pool(parents.flatMap(family)));
    return {direct,children,columns,related,chainSteps,cells,headers,pool,all:pool([...direct.keys()])};
  }
  // The environment has already been selected. Compare evidence across
  // aliases within each platform before taking the union of platforms.
  function coverage(group,lens){
    const rules=lens==='detect', positive=new Set(), gaps=new Set();
    let conflict=false;
    for(const r of group) for(const slice of r.availability){
      if(rules?slice.rule:slice.available) positive.add(slice.platform);
      if(rules?slice.ruleGap:slice.gap) gaps.add(slice.platform);
      if(!rules && slice.conflict) conflict=true;
    }
    const gapPlatforms=[...gaps];
    conflict ||= gapPlatforms.some(os=>positive.has(os));
    return {conflict,gapPlatforms};
  }
  function measure(p,lens) {
    const l=lenses[lens];
    if(!l.hit){
      const [n,d]=lens==='mapping'?[p.mapped.length,p.entries.length]:[p.variants,p.memberships];
      const implementations=lens==='variants'?p.groups.size:0;
      const segments=implementations?[...p.groups.keys()].map(id=>({id,state:'yes'})):[];
      return {n,d,known:n,segments,implementations,
        tone:n?(n===d?'full':'some'):implementations?'some':''};
    }
    const segments=[];
    for(const [id,group] of p.groups){
      const disputed=l.gap && coverage(group,lens).conflict;
      const gap=l.gap && group.some(l.gap);
      const hit=group.some(l.hit);
      const state=disputed?'conflict':hit?'yes':gap?'gap':
        l.known && group.some(l.known)?'low':group.some(r=>r.telemetryGap)?'missing':'unknown';
      segments.push({id,state,hit:hit && state!=='conflict',known:!!(hit || gap || state==='low' || disputed)});
    }
    const n=segments.filter(s=>s.hit).length, d=segments.length, known=segments.filter(s=>s.known).length;
    const conflicts=segments.filter(s=>s.state==='conflict').length;
    return {n,d,known,segments,conflicts,tone:n===0?'':n===d?'full':n*2>=d?'half':'some'};
  }
  return {lenses,project,measure,unique,coverage};
})();
if(typeof module!=='undefined') module.exports=NavigatorEngine;
