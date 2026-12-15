// Session-only preview. Full release and evidence verification remains in read_atlas.
async function previewAtlas(file, data) {
  const bytes=await file.arrayBuffer();
  const atlas=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
  if(!['mc-tag-atlas/1','mc-procedure-atlas/1'].includes(atlas.schema) ||
     atlas.catalog?.sha256!==data.index.digest || !Array.isArray(atlas.techniques) ||
     !atlas.techniques.length) throw Error('Expected a compatible Enterprise atlas JSON.');
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
    n=>n.toString(16).padStart(2,'0')).join('');
  const staging=new Map();
  const {techniques,fetches,...metadata}=atlas;
  for(const group of techniques){
    const {id,counts,procedures,cores}=group;
    if(typeof id!=='string'||!Object.hasOwn(data.index.rows,id)||staging.has(id))
      throw Error('Unknown or duplicate technique.');
    const coreIds=new Set(cores.map(c=>c.id));
    const memberships=procedures.flatMap(p=>p.memberships);
    if(coreIds.size!==cores.length || !cores.every(c=>Array.isArray(c.procedures)) ||
       memberships.some(m=>!coreIds.has(m.core) || !Array.isArray(m.warrants)) ||
       procedures.some(p=>!Array.isArray(p.memberships) || !Array.isArray(p.citations) ||
         p.citations.some(c=>!Array.isArray(c.warrants))) ||
       counts.procedures!==procedures.length || counts.memberships!==memberships.length ||
       counts.placed!==procedures.filter(p=>p.memberships.length).length)
      throw Error('Inconsistent mapping structure.');
    const ids=procedures.map(p=>p.id);
    if(new Set(ids).size!==ids.length || counts.unplaced!==procedures.length-counts.placed)
      throw Error('Inconsistent procedure roster.');
    const bytesForRoster=new TextEncoder().encode(ids.sort().join('\n'));
    const roster=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytesForRoster)),
      n=>n.toString(16).padStart(2,'0')).join('');
    const reviewed=roster===data.index.rows[id].roster;
    const key=hash+'-'+id;
    staging.set(id,{summary:{id,key,schema:atlas.schema,counts,cores:[...coreIds],
      variants:memberships.filter(m=>m.variant).length,preview:true,reviewed,
      origins:[{label:'Unverified preview · '+file.name}]},detail:{group,metadata,fetches}});
  }
  return staging;
}
