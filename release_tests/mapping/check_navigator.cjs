// Run with node check_navigator.cjs research.html demo.html [atlas.json].
const assert=require('node:assert/strict'),fs=require('node:fs');
const {pathToFileURL,fileURLToPath}=require('node:url');
const {chromium}=require(process.env.ATLAS_PLAYWRIGHT||'playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM});
 try{
 for(const width of [1450,390,320]){
  const context=await browser.newContext({offline:true,viewport:{width,height:850},colorScheme:'light'});
  const page=await context.newPage(), errors=[], remote=[];
  page.setDefaultTimeout(5000);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())});
  if(width===320) await page.addInitScript(()=>Object.defineProperty(window,'localStorage',{get(){throw Error('denied')}}));
  const click=s=>page.locator(s).first().click();
  const txt=async s=>{
    // Compressed detail blocks load asynchronously after a cell click.
    if(s==='#body') await page.waitForSelector('dialog[open] #body h3');
    return page.locator(s).first().innerText();
  };
  const select=(id,v)=>page.selectOption('#'+id,v);
  const find=v=>page.fill('#query',v);
  const cell=id=>'.cell[data-id="'+id+'"]';
  const geometry=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
    (!document.querySelector('dialog').open||document.querySelector('dialog').scrollWidth<=innerWidth)));
  await page.goto(pathToFileURL(process.argv[2]).href);
  assert.match(await txt('#summary'),/3 mapped.*26 behaviors.*0 modeled/);
  assert.equal(await page.locator('.head').count(),15);
  assert.equal(await page.locator('.cell').count(),259);
  await geometry();
  await click('[data-expand="T1614"]');
  assert(await page.locator(cell('T1614.001')).isVisible());
  await click('#expand');assert(await page.locator('.cell').count()>700);
  await click('#expand');
  await click('#mapped');assert.equal(await page.locator('.cell').count(),3);
  await click('#terms');await click('#theme');
  assert.equal(await page.locator('html.dark').count(),1);
  assert.match(await txt('#summary'),/26 maneuvers/);
  await click(cell('T1124'));
  assert.match(await txt('#body'),/Partially mapped/);
  await click('.core summary');assert.match(await txt('.core'),/P · Preconditions/);
  await click('[data-filter]');
  await click('.procedure summary');
  await click('.procedure details summary');
  assert.match(await page.locator('.procedure a').first().getAttribute('href'),/^https?:/);
  const href=await page.locator('.map').evaluate(a=>a.href);
  assert(fs.existsSync(fileURLToPath(href)));
  await geometry();
  await page.keyboard.press('Escape');
  await click('#reset');
  await select('platform','Windows');
  await select('tactic','discovery');assert.equal(await page.locator('.head').count(),1);
  await find('T1614.001');await click(cell('T1614.001'));assert.match(await txt('#body'),/42 procedures/);
  await click('#close');await select('lens','detect');
  assert.match(await txt('.head'),/Unknown/);
  await click('#about');
  if(process.argv[4]&&width===1450){
    await page.setInputFiles('#import',process.argv[4]);
    await page.waitForSelector('.core');
    assert.match(await txt('#body'),/Unverified session preview/);
    await page.locator('#body [data-source]').first().selectOption({index:0});
    await page.waitForFunction(()=>!document.getElementById('body').textContent.includes('Unverified session preview'));
    assert.doesNotMatch(await txt('#body'),/Unverified session preview/);
    await click('#back');
  }
  if(width===1450){
    const promise=page.waitForEvent('download');await click('#export');
    const output=fs.readFileSync(await (await promise).path(),'utf8');
    assert.match(output,/Windows/);assert.match(output,/T1614.001/);assert.match(output,/description_sha256/);
  }
  await click('#close');
  await page.goto(pathToFileURL(process.argv[3]).href);
  assert.match(await txt('#mode'),/Synthetic/);
  await find('T1053.005');
  await click(cell('T1053.005'));
  assert.match(await txt('#body'),/2 \/ 6 modeled/);
  assert.equal(await page.locator('tbody tr').count(),6);
  assert.match(await txt('table'),/Gap/);assert.match(await txt('table'),/unavailable/);
  await geometry();await click('#close');
  await click('#strips');assert.equal(await page.locator('.strip').count(),0);
  await click('#reset');
  for(const lens of ['mapping','variants','observe','detect','robust','validate','chain']){
    await select('lens',lens);
    assert.equal(await page.locator('.head').count(),15);
  }
  assert.equal(await page.locator('#matrix svg path').count(),3);
  await click('#route button');assert.match(await txt('#body'),/Clock read trace/);
  await click('#close');await find('T1543.003');await click(cell('T1543.003'));
  assert.match(await txt('#body'),/Shared observable/);
  await geometry();
  assert.deepEqual(errors,[]);assert.deepEqual(remote,[]);
  console.log(width,'PASS offline, scope, theme, expansion, drill-down, evidence, lenses, paths, geometry');
  if(width===1450 && process.argv[5]){
    await page.goto(pathToFileURL(process.argv[5]).href);
    assert.match(await txt('#summary'),/400 mapped.*400 behaviors.*0 modeled/);
    await click('#expand');await select('lens','variants');
    await click('.cell.full');await page.waitForSelector('.procedure');assert.equal(await page.locator('.procedure').count(),12);
    assert.deepEqual(errors,[]);assert.deepEqual(remote,[]);
    console.log('PASS 400-entry scaling snapshot, expansion and 12-procedure drill-down');
  }
  // Optional directory of partial, coexist and chain review snapshots.
  if(process.argv[6]){
    const fixture=async name=>page.goto(pathToFileURL(require('node:path').join(process.argv[6],name+'.html')).href);
    await fixture('partial');
    await select('placement','partial');
    assert.match(await txt(cell('T1614')),/Partial roster/);
    await click(cell('T1614'));
    assert.match(await txt('#body'),/Partial roster/);
    await click('#close');
    await fixture('coexist');
    await select('lens','detect');
    for(const [os,mark] of [['Windows','1/1'],['Linux','0/1'],['','1/1']]){
      await select('platform',os);
      assert((await txt(cell('T1124'))).includes(mark));
    }
    await click(cell('T1124'));
    assert.match(await txt('table'),/Mapped · Gap on Linux/);
    await click('#close');
    await fixture('chain');
    await select('lens','chain');
    assert.match(await txt('#route'),/Outside scope/);
    assert.doesNotMatch(await txt('#route'),/T1124/);
    assert.equal(await page.locator('#matrix svg path').count(),0);
    await click(cell('T1614'));
    assert.equal(await page.locator('#body [data-id="T1124"]').count(),0);
    await geometry();
    assert.deepEqual(errors,[]);assert.deepEqual(remote,[]);
    console.log(width,'PASS partial roster, platform union, sequence scope');
  }
  await context.close();
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
