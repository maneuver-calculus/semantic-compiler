const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require(process.env.ATLAS_PLAYWRIGHT||'playwright');
const release='9d4071b1c53a5f5509241b77e7fe92a6262f6e2e2f2ec7516becc13362089099';
const direct=process.argv[2]&&path.resolve(process.argv[2]);
const source=JSON.parse(fs.readFileSync(path.join(direct||path.join(__dirname,'atlas',release),'atlas.json')));
function geometry(){
  const diagram=document.querySelector('svg.diagram');
  const labels=[...diagram.querySelectorAll('text')].map(el=>({name:el.textContent,box:el.getBBox()}));
  const bugs=new Set();
  for(const [i,{name,box:a}] of labels.entries()){
    for(const {name:other,box:b} of labels.slice(i+1)){
      if(Math.min(a.x+a.width,b.x+b.width)-Math.max(a.x,b.x)>1 && Math.min(a.y+a.height,b.y+b.height)-Math.max(a.y,b.y)>1)bugs.add(name+' collides with '+other);
    }
  }
  const entries=[...diagram.querySelectorAll('.entry')];
  const edges=[...diagram.querySelectorAll('.edge')].map(group=>{
    const line=group.querySelector('.wire');
    const {row,from,to}=group.dataset;
    const length=line.getTotalLength();
    for(const [i,k] of [from,to].entries()){
      const a=entries.find(x=>x.dataset.row===row&&x.dataset.code===k);
      const box=a.querySelector('rect').getBBox(), point=line.getPointAtLength(i*length);
      if(Math.min(Math.abs(point.x-box.x),Math.abs(point.x-box.x-box.width))>1||Math.abs(point.y-box.y-box.height/2)>1)bugs.add('Bad endpoint '+row);
    }
    for(let step=0;step<=length;step+=2){
      const p=line.getPointAtLength(step);
      for(const {name,box} of labels){
        if(p.x>=box.x && p.x<=box.x+box.width && p.y>box.y+.5 && p.y<box.y+box.height-.5)bugs.add('Path crosses '+name);
      }
    }
    return [row,from,to];
  });
  return {issues:[...bugs],edges,entries:entries.map(a=>[a.dataset.row,a.dataset.code,[...a.querySelectorAll('text')].map(t=>t.textContent).join(' ')])};
}
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.ATLAS_CHROMIUM||undefined});
 try{
 const tagged=direct||process.env.TAG_MAPS_ROOT;
 for(const g of source.techniques.slice(tagged?0:1)){
   const base=g.name.replaceAll(' ','-');
   let file=path.resolve(__dirname,base+'.html');
   if(direct)file=path.join(direct,'map.html');
   else if(tagged){
     const root=path.join(tagged,g.id,'releases');
     file=path.resolve(root,fs.readFileSync(path.join(root,'CURRENT'),'utf8').trim(),'map.html');
   }
   const url=pathToFileURL(file).href;
   const codes=Object.fromEntries(g.cores.map((c,i)=>[c.id,tagged?String(i+1):String.fromCharCode(65+i)]));
   for(const [width,theme] of [[1366,'light'],[390,'dark'],[320,'light']]){
    const ctx=await browser.newContext({offline:true,viewport:{width,height:900},colorScheme:theme});
    if(width===320)await ctx.addInitScript(()=>Object.defineProperty(window,'localStorage',{get(){throw Error('storage denied')}}));
    const page=await ctx.newPage(),errors=[];
    page.setDefaultTimeout(6500);
    page.on('pageerror',e=>errors.push(String(e)));page.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())});
    await page.goto(url);
    const svg=page.locator('.diagram');
    const mode=()=>page.evaluate(()=>getComputedStyle(document.documentElement).colorScheme);
    assert.equal(await mode(),theme);
    const result=await page.evaluate(geometry);
    if(process.env.MAP_QA_DIR)await page.screenshot({path:path.join(process.env.MAP_QA_DIR,base+width+'.png')});
    assert.equal(await page.locator('.proc').count(),g.counts.procedures);
    assert.equal(await page.locator('.placements li').count(),g.counts.memberships);
    assert.equal(await page.locator('.citation').count(),g.counts.citation_edges);
    assert.equal(await page.locator('.warrant[id^=w-]').count(),g.counts.warrants);
    const expected=g.procedures.flatMap(r=>(r.memberships.length?r.memberships.map(m=>codes[m.core]):['?']).map(code=>[r.id,code,r.subject]));
    assert.deepEqual(result.entries.sort(),expected.sort());
    assert.equal(result.edges.length,g.counts.memberships-g.counts.placed);
    for(const r of g.procedures.filter(p=>p.memberships.length>1)){
      const found=result.edges.filter(([rid])=>rid===r.id);
      const seen=new Set([codes[r.memberships[0].core]]);
      for(let repeat=0;repeat<found.length;repeat++)for(const [,a,b] of found)if(seen.has(a)||seen.has(b)){seen.add(a);seen.add(b)}
      assert.deepEqual([...seen].sort(),r.memberships.map(m=>codes[m.core]).sort());
    }
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&document.querySelector('#viewport').scrollWidth<=document.querySelector('#viewport').clientWidth+1));
    const missing=await page.locator('a[href^="#"]').evaluateAll(as=>as.filter(a=>!document.getElementById(a.getAttribute('href').slice(1))).length);
    assert.equal(missing,0);
    if(width===1366&&process.env.PLATE_CAPTURES&&!tagged){
      const size=await svg.evaluate(s=>({width:s.viewBox.baseVal.width+180,height:s.viewBox.baseVal.height+260}));
      await page.setViewportSize(size);
      await page.locator('#actual').click();
      await svg.screenshot({path:path.resolve(__dirname,base+'.png')});
      await page.setViewportSize({width,height:900});await page.locator('#fit').click();
    }
    console.log(g.id,width,'geometry',result.issues);
    if(process.env.GEOMETRY_ONLY){await ctx.close();break}
    assert.deepEqual(result.issues,[]);
    const sample=g.procedures.reduce((a,b)=>a.memberships.length>=b.memberships.length?a:b);
    const degree=sample.memberships.length;
    await page.locator('#query').fill(sample.id);await page.keyboard.press('Enter');
    assert.equal(await page.locator('.entry.current').count(),Math.max(1,degree));
    assert.equal(await page.locator('.edge.current').count(),Math.max(0,degree-1));
    await page.locator('#theme').click();assert.notEqual(await mode(),theme);assert.equal(await page.locator('.edge.current').count(),Math.max(0,degree-1));
    await page.locator('#inspect').click();await page.locator('dialog[open]').waitFor();
    assert.equal(await page.locator('dialog .shown').getAttribute('id'),sample.id);
    if(degree){
    await page.locator('.shown .placements a[data-jump=core]').first().click();
    await page.locator('dialog .core.shown').waitFor();await page.locator('#previous').click();
    assert.equal(await page.locator('dialog .shown').getAttribute('id'),sample.id);
    }
    await page.locator('#close').click();
    await page.locator('#reset').click();assert.equal(await page.locator('.entry.current').count(),0);
    await page.locator('#shared').click();
    assert.equal(await page.locator('.entry:not(.dim)').count(),g.counts.memberships-g.counts.placed+g.counts.multi);
    await page.locator('#more').click();await page.locator('#less').click();await page.locator('#fit').click();
    await page.locator('#reset').click();
    if(g.counts.unplaced){
    const openCase=page.locator('.entry[data-code="?"]').first();await openCase.click();
    await page.locator('#inspect').click();assert.ok((await page.locator('dialog .shown').innerText()).includes('Open question'));
    await page.keyboard.press('Escape');
    }
    if(g.cores.length){
    await page.locator('.head').first().click();await page.locator('dialog .core.shown').waitFor();
    await page.locator('#close').click();
    }
    const withSource=g.procedures.find(r=>r.memberships.some(m=>m.warrants.length));
    if(withSource){
    await page.locator('#query').fill(withSource.id);await page.keyboard.press('Enter');
    await page.locator('#inspect').click();
    const sourceLink=page.locator('.shown a[data-jump=warrant]').first();
    const target=await sourceLink.getAttribute('href');
    await sourceLink.click();await page.locator(target).waitFor({state:'visible'});
    await page.locator('#close').click();
    }
    await page.reload();
    assert.equal(await mode(),width===320?theme:theme==='dark'?'light':'dark');
    assert.deepEqual(errors,[]);console.log('passed',g.id,width,expected.length,'names incl. open',result.edges.length,'lines');
    await ctx.close();
   }
 }
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
