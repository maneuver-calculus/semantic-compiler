// Optional browser acceptance and timing harness. No hosted assets.
const {chromium}=require(process.env.ATLAS_PLAYWRIGHT||'playwright');
const {pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
const file=pathToFileURL(process.argv[2]).href;
function median(values){
 const list=[...values].sort((a,b)=>a-b),mid=Math.floor(list.length/2);
 return list.length%2?list[mid]:(list[mid-1]+list[mid])/2;
}
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM});
 const report={version:browser.version(),offline:true,loads:[],widths:[]};
 try{
  for(const width of [1440,390,320]){
   const page=await browser.newPage({offline:true,viewport:{width,height:900},colorScheme:'light'});
   page.setDefaultTimeout(8000);
   const errors=[],remote=[];
   page.on('pageerror',e=>errors.push(e.message));
   page.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())});
   if(width===320) await page.addInitScript(()=>Object.defineProperty(window,'localStorage',{get(){throw Error('denied')}}));
   const cdp=await page.context().newCDPSession(page);
   const heap=async()=>Math.round((await cdp.send('Runtime.getHeapUsage')).usedSize/1048576*10)/10;
   const geometry=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
      (!drawer.open || drawer.scrollWidth<=innerWidth)));
   const click=s=>page.locator(s).first().click();
   const query=v=>page.fill('#query',v);
   const select=(id,v)=>page.selectOption('#'+id,v);
   const close=()=>page.keyboard.press('Escape');
   const open=async id=>{
     await query(id);
     await click('.cell[data-id="'+id+'"]');
     await page.waitForSelector('dialog[open] #title');
   };
   for(let i=0;i<(width===1440?3:1);i++){
     await page.goto(file);
     await page.waitForSelector('.head');
     const duration=await page.evaluate(()=>performance.getEntriesByType('navigation')[0].loadEventEnd);
     if(width===1440) report.loads.push(duration);
   }
   assert.equal(await page.locator('.head').count(),15);
   assert.equal(await page.locator('.cell').count(),259);
   assert.match(await page.innerText('#summary'),/619 mapped.*2345 behaviors/);
   if(width===1440){
     report.initialHeapMiB=await heap();
     if(process.env.SCREEN)await page.screenshot({path:process.env.SCREEN});
     const measures=await page.evaluate(async()=>{
       const search=[],drill=[];
       const queries=['T1614','clock','T1105','cloud','T1566.001','discovery','agent','system','T1124',''];
       for(let i=0;i<3;i++)for(const q of queries){
         const start=performance.now();
         $('query').value=q;$('query').dispatchEvent(new Event('input'));
         void frame.offsetHeight;
         search.push(performance.now()-start);
       }
       for(const id of ['T1124','T1614','T1005','T1053.005','T1082','T1614.001','T1105','T1047','T1548','T1059.001']){
         const start=performance.now();await panel(id);
         void drawer.offsetHeight;
         drill.push([id,performance.now()-start]);
         drawer.close();await new Promise(r=>requestAnimationFrame(r));
       }
       return {search,drill};
     });
     report.searchMedianMs=median(measures.search);
     report.searchMaxMs=Math.max(...measures.search);
     report.drill=measures.drill;
     report.drillMedianMs=median(measures.drill.map(r=>r[1]));
     report.afterDrillHeapMiB=await heap();
     await page.waitForTimeout(100);
   }
   await click('#reset');await geometry();await click('#expand');
   assert(await page.locator('.cell').count()>700);
   await click('#expand');await click('#theme');await click('#terms');
   assert(await page.locator('html.dark').count());
   await select('placement','unresolved');
   await open('T1614');assert.match(await page.innerText('#body'),/27 of 28 procedures placed/);
   await click('#connected summary');
   await page.waitForSelector('#drawing svg');
   await click('#resize');
   await page.locator('#drawing .entry').first().evaluate(el=>el.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true})));
   await page.waitForSelector('.procedure[open]');
   await select('coreFilter','');await page.fill('#find','');
   await page.locator('.procedure').evaluateAll(all=>all.forEach(el=>el.open=true));
   await page.waitForFunction(()=>document.querySelectorAll('.procedure a').length>0);
   assert.equal(await page.locator('.procedure summary').filter({hasText:'Alternate edition ·'}).count(),11);
   await geometry();await close();await click('#reset');
   await open('T1011');assert.match(await page.innerText('#body'),/No direct examples/);
   await close();await open('T1105');assert.equal(await page.locator('.procedure').count(),531);
   await click('.core summary');await click('[data-filter]');await click('.procedure summary');
   await page.waitForSelector('.procedure[open] small');await geometry();await close();
   await click('#reset');await select('platform','Windows');await select('tactic','discovery');
   for(const lens of ['mapping','variants','observe','detect','robust','validate','chain']){
     await select('lens',lens);assert.equal(await page.locator('.head').count(),1);
   }
   await click('#reset');await click('#summary');assert.match(await page.innerText('#body'),/17636 procedures · 648 unresolved/);
   await close();
   if(width===1440){
     report.decoded=await page.evaluate(async()=>{
       let count=0;
       for(const [id,k] of Object.entries(chosen)){
         const a=await unpack(k);
         if(a.group.id!==id||!$('map-'+k))throw Error(id);
         count+=a.group.procedures.length;
       }
       return count;
     });
     assert.equal(report.decoded,17636);
     if(process.env.EXPORT_MD){
       await click('#about');const download=page.waitForEvent('download',{timeout:60000});
       await click('#export');await (await download).saveAs(process.env.EXPORT_MD);
     }
   }
   assert.deepEqual(errors,[]);assert.deepEqual(remote,[]);
   report.widths.push(width);
   await page.close();
  }
  console.log(JSON.stringify(report,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
