"""Real Edge/Playwright journey against a fresh local fixture world. No model call.

Uses existing tooling only. Optional --artifacts saves desktop/narrow screenshots.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

from research_swss.__main__ import initialize
from research_swss.integration import ScriptedProvider
from research_swss.server import create_server
from research_swss.store import ResearchStore

JOURNEY = r'''
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const config=JSON.parse(process.env.SWSS_BROWSER_TEST);
(async()=>{
  const browser=await chromium.launch({executablePath:config.browser,headless:true});
  const context=await browser.newContext({viewport:{width:1360,height:1000},acceptDownloads:true});
  const page=await context.newPage(); page.setDefaultTimeout(90000);
  const errors=[]; page.on('pageerror',e=>errors.push(e.message));
  page.on('response', async response=>{if(response.url().includes('/api/command')) {const body=await response.json(); if(response.status()>=400 || ['rejected','conflict'].includes(body.status)) console.error('API command:', body);}});
  async function idle(){await page.waitForFunction(()=>!document.body.hasAttribute('aria-busy'));}
  async function openRail(){
    await idle();
    if(await page.locator('#rail-toggle').isVisible() && await page.locator('#rail-toggle').getAttribute('aria-expanded')!=='true') await page.click('#rail-toggle');
  }
  async function view(name){await openRail(); await page.locator('.rail [data-view="'+name+'"]').click(); await page.locator('[data-panel="'+name+'"]').waitFor({state:'visible'});}
  async function whole(){await openRail(); await page.click('#whole'); await page.locator('#notice').filter({hasText:'Whole picture restored'}).waitFor(); await idle();}
  async function noOverflow(){
    const overflow=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,
      elements:[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>innerWidth+1).map(e=>({tag:e.tagName,id:e.id,width:e.getBoundingClientRect().width,right:e.getBoundingClientRect().right})).slice(0,12)}));
    assert.ok(overflow.scroll<=overflow.width,JSON.stringify(overflow));
  }
  async function inspectGraphMember(){
    await idle();
    const member=page.locator('#map-canvas [data-member]').first();
    const recordId=await member.getAttribute('data-record-id');
    await member.focus(); await page.keyboard.press('Enter');
    await page.locator('#inspector').waitFor({state:'visible'}); await idle();
    assert.ok(await page.locator('#inspection .exact').count());
    assert.equal(await page.locator('#inspector-title').evaluate(el=>el===document.activeElement),true);
    await page.keyboard.press('Escape'); await page.locator('#inspector').waitFor({state:'hidden'});
    assert.equal(await page.evaluate(()=>document.activeElement?.getAttribute('data-record-id')),recordId);
  }
  await page.goto(config.url);
  await page.locator('#notice').filter({hasText:'Restored your saved question'}).waitFor();
  assert.match(await page.locator('#title').innerText(),/MC synthetic examples/);
  assert.match(await page.locator('#origin').innerText(),/Authored grounded/);
  assert.equal(new URL(page.url()).hash,'');
  assert.ok(await page.locator('.concept-card').count()>=5);
  assert.ok(await page.locator('#map-canvas [data-concept]').count()>=5);
  assert.equal(await page.locator('#account').isVisible(),false);
  assert.equal(await page.locator('#map-canvas svg').getAttribute('role'),'group');
  console.log('PASS opening synthetic MC corpus account');
  if(config.artifacts) await page.screenshot({path:config.artifacts+'/desktop.png',fullPage:true});
  await idle();
  const fittedViewBox=await page.locator('#map-canvas svg').getAttribute('viewBox');
  await page.click('#map-zoom-in'); assert.notEqual(await page.locator('#map-canvas svg').getAttribute('viewBox'),fittedViewBox);
  await page.click('#map-fit'); assert.equal(await page.locator('#map-canvas svg').getAttribute('viewBox'),fittedViewBox);
  await page.locator('#map-canvas .map-node--account').focus(); await page.keyboard.press('Enter');
  await page.locator('#account').waitFor({state:'visible'}); assert.ok(await page.locator('#spans .account-span').count());
  await view('map');
  await idle(); await page.locator('#map-canvas [data-concept]').first().focus(); await page.keyboard.press('Enter');
  await page.locator('#notice').filter({hasText:'Opened the concept account'}).waitFor();
  assert.match(await page.locator('#title').innerText(),/Identity/);
  assert.ok(await page.locator('.meaning').count()>1);
  await inspectGraphMember();
  console.log('PASS keyboard concept graph, exact inspector and Escape focus return');
  await view('notes');
  assert.equal(await page.locator('[data-panel="notes"] details').getAttribute('open'),'');
  for(const kind of ['member','composite','unresolved']) {
    await page.selectOption('#attachment-kind',kind);
    await page.fill('#attachment-text',kind+' attachment exact bytes');
    await idle(); await page.click('#attachment-save'); await idle();
    await page.locator('#notice').filter({hasText:'Exact scoped note preserved'}).waitFor();
  }
  console.log('PASS exact inspector and all scoped note kinds');
  await page.fill('#bridge-text','Candidate common account with separate authority roles.');
  await page.fill('#bridge-preserved','The question about identity.');
  await page.fill('#bridge-differences','Source versions and authority remain distinct.');
  await page.selectOption('#bridge-target',{index:1});
  await page.click('#bridge-save');
  await page.locator('#notice').filter({hasText:'Candidate bridge saved'}).waitFor();
  await view('capture');
  await page.fill('#capture-origin','note:browser-journey');
  await page.fill('#capture-text','<script>window.SWSS_INJECTED=true</script> The witness identity needs its declared scope.');
  await page.click('#capture');
  await page.locator('#notice').filter({hasText:'Source bytes and origin captured'}).waitFor();
  await page.click('#integrate');
  await page.locator('#notice').filter({hasText:'Saved a new candidate account'}).waitFor();
  assert.match(await page.locator('#origin').innerText(),/Scripted test double/);
  assert.equal(await page.evaluate(()=>window.SWSS_INJECTED),undefined);
  console.log('PASS bridge, inert capture and explicit scripted integration');
  const paragraph='My exact paragraph.\n  Preserve the author’s wording — and scope.';
  await view('author');
  await page.fill('#author-text',paragraph); await page.click('#author-save');
  await page.locator('#author-status').filter({hasText:'Exact paragraph saved'}).waitFor();
  await view('meanings');
  await page.locator('.meaning input[type=checkbox]').first().check();
  await page.click('#separate'); await page.fill('#split-reason','Keep specification meaning separate from implementation assessment.');
  await page.getByRole('button',{name:'Preview exact separation',exact:true}).click();
  await page.locator('#split-preview .receipt').waitFor();
  for(const label of ['same member','original composite revision','placement question retained']) assert.match(await page.locator('#split-preview').innerText(),new RegExp(label));
  await page.getByRole('button',{name:'Apply this separation',exact:true}).click();
  await page.locator('#notice').filter({hasText:'Separated meanings'}).waitFor();
  assert.equal(await page.inputValue('#author-text'),paragraph);
  await view('author');
  await page.fill('#author-text',paragraph+'\nLater contribution.'); await page.click('#author-save');
  await page.locator('#author-status').filter({hasText:'Exact paragraph saved'}).waitFor();
  await view('meanings');
  await page.click('#undo'); await page.locator('#notice').filter({hasText:'was compensated'}).waitFor();
  assert.equal(await page.inputValue('#author-text'),paragraph+'\nLater contribution.');
  console.log('PASS split preview, apply, undo and exact later author paragraph');
  await page.locator('.meaning button').first().click(); await page.locator('#inspector').waitFor({state:'visible'});
  await page.locator('#correction summary').click();
  await page.fill('#correct-text','Specific intended author meaning, scoped to this assertion.');
  await page.fill('#correct-reason','The author selects this exact meaning.');
  await page.click('#correct-apply');
  await page.locator('#notice').filter({hasText:'Specific author meaning recorded'}).waitFor();
  assert.match(await page.locator('#inspection').innerText(),/user_intended_meaning/);
  const selectedTitle=await page.locator('#title').innerText();
  // Fresh page / session storage retains capability. Persisted scene restores passage.
  await page.reload();
  await page.locator('#inspector').waitFor({state:'visible'});
  assert.equal(await page.locator('#title').innerText(),selectedTitle);
  assert.match(await page.locator('#inspection').innerText(),/Specific intended author meaning/);
  assert.equal(await page.inputValue('#author-text'),paragraph+'\nLater contribution.');
  console.log('PASS exact author decision and saved passage reload');
  await page.click('#close-inspector');
  await view('checked');
  await page.click('#evaluate'); await page.locator('#task-result').filter({hasText:'supported'}).waitFor();
  assert.match(await page.locator('#task-result').innerText(),/exact/);
  await page.selectOption('#witness-choice','separate'); await page.click('#evaluate');
  await page.locator('#task-result').filter({hasText:'no-witness'}).waitFor();
  await page.selectOption('#witness-choice','shared'); await page.selectOption('#task-mode','hypothetical'); await page.click('#evaluate');
  await page.locator('#task-result').filter({hasText:'Hypothetical branch'}).waitFor();
  assert.match(await page.locator('#task-result').innerText(),/no-witness/);
  console.log('PASS finite checked and hypothetical witness uses');
  await view('world');
  assert.equal(await page.locator('footer details').getAttribute('open'),'');
  const downloadEvent=page.waitForEvent('download'); await page.click('#export'); const download=await downloadEvent;
  const downloaded=await download.path();
  await page.setInputFiles('#import-file',downloaded); await page.click('#import');
  await page.locator('#exchange-result').filter({hasText:'Restored isolated world'}).waitFor();
  // The responsive graph and complete linear alternative both support keyboard navigation.
  await page.setViewportSize({width:320,height:740}); await whole();
  await page.waitForFunction(()=>document.getElementById('map-canvas').dataset.layout==='stacked');
  await noOverflow();
  if(config.artifacts) await page.screenshot({path:config.artifacts+'/narrow-map.png',fullPage:true});
  await page.locator('#map-canvas [data-concept]').first().focus(); await page.keyboard.press('Enter');
  await page.locator('#notice').filter({hasText:'Opened the concept account'}).waitFor();
  await inspectGraphMember(); await noOverflow();
  console.log('PASS 320px conceptual map, keyboard source inspection and Escape focus return');
  await page.click('#linear');
  assert.equal(await page.locator('#linear').getAttribute('aria-pressed'),'true');
  await whole();
  await idle(); await page.locator('.concept-card').first().focus(); await page.keyboard.press('Enter');
  await page.locator('#notice').filter({hasText:'Opened the concept account'}).waitFor();
  await idle(); await page.locator('.meaning button').first().focus(); await page.keyboard.press('Enter');
  await page.locator('#inspector').waitFor({state:'visible'});
  await idle(); await page.locator('#close-inspector').focus(); await page.keyboard.press('Enter');
  await page.locator('#inspector').waitFor({state:'hidden'});
  if(config.artifacts) await page.screenshot({path:config.artifacts+'/narrow.png',fullPage:true});
  await noOverflow();
  assert.deepEqual(errors,[]);
  await context.close(); await browser.close();
  console.log('PASS: synthetic corpus fixture, keyboard graph/inspector and Escape focus, inert capture, explicit scripted integration, bridge, attachment routing, split/undo, exact author correction/paragraph, saved-scene reload, checked/shared/separate/branch, private export/isolated import, 320px map and keyboard linear route.');
})().catch(error=>{console.error(error);process.exit(1);});
'''

RESTORE_JOURNEY = r'''
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const config=JSON.parse(process.env.SWSS_BROWSER_TEST);
(async()=>{
  const browser=await chromium.launch({executablePath:config.browser,headless:true});
  const page=await browser.newPage({viewport:{width:320,height:740}}); page.setDefaultTimeout(90000);
  await page.goto(config.url);
  await page.locator('#inspector').waitFor({state:'visible'});
  assert.equal(await page.locator('#title').innerText(),config.expected_title);
  assert.equal(await page.locator('#inspection .exact').first().innerText(),config.expected_passage);
  assert.equal(await page.inputValue('#author-text'),config.expected_author);
  assert.equal(new URL(page.url()).hash,'');
  assert.equal(await page.evaluate(()=>window.SWSS_INJECTED),undefined);
  const savedId=await page.inputValue('#saved-account');
  await page.waitForFunction(()=>!document.body.hasAttribute('aria-busy'));
  await page.click('#close-inspector'); await page.click('#rail-toggle'); await page.click('#whole');
  await page.locator('#notice').filter({hasText:'Whole picture restored'}).waitFor();
  await page.waitForFunction(()=>!document.body.hasAttribute('aria-busy'));
  await page.click('#rail-toggle'); await page.selectOption('#saved-account',savedId); await page.click('#open-saved');
  await page.locator('#notice').filter({hasText:'Restored the selected saved account revision'}).waitFor();
  assert.equal(await page.locator('#title').innerText(),config.expected_title);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await page.evaluate(()=>window.scrollTo(0,0));
  if(config.artifacts) await page.screenshot({path:config.artifacts+'/narrow-viewport.png'});
  await browser.close();
  console.log('PASS fresh server process + fresh browser context restore exact saved concept, inspector passage and authored paragraph');
})().catch(error=>{console.error(error);process.exit(1);});
'''

MAP_JOURNEY = r'''
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const config=JSON.parse(process.env.SWSS_BROWSER_TEST);
(async()=>{
  const browser=await chromium.launch({executablePath:config.browser,headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1440,height:1000}}); page.setDefaultTimeout(90000);
    const errors=[]; page.on('pageerror',error=>errors.push(error.message));
    const idle=()=>page.waitForFunction(()=>!document.body.hasAttribute('aria-busy'));
    const box=()=>page.locator('#map-canvas svg').getAttribute('viewBox');
    await page.goto(config.url);
    await page.locator('#notice').filter({hasText:'Restored your saved question'}).waitFor(); await idle();
    const initial=await box();
    for(let index=0;index<3;index++) {
      await page.click('#map-zoom-in');
      for(const id of ['map-zoom-in','map-zoom-out','map-fit']) {
        assert.equal(await page.locator('#'+id).evaluate(element=>{
          const bounds=element.getBoundingClientRect();
          return element.contains(document.elementFromPoint(bounds.x+bounds.width/2,bounds.y+bounds.height/2));
        }),true,id+' remains hit-testable after zoom');
      }
    }
    assert.notEqual(await box(),initial);
    const beforePan=await box(), bounds=await page.locator('#map-canvas svg').boundingBox();
    await page.mouse.move(bounds.x+bounds.width*.55,bounds.y+bounds.height*.95);
    await page.mouse.down(); await page.mouse.move(bounds.x+bounds.width*.55-35,bounds.y+bounds.height*.95-25,{steps:5}); await page.mouse.up();
    assert.notEqual(await box(),beforePan,'Dragging empty canvas pans the zoomed graph');
    await page.click('#map-fit'); assert.equal(await box(),initial);
    await page.locator('#map-canvas .map-node--account').focus(); await page.keyboard.press('Enter');
    await page.locator('#account').waitFor({state:'visible'}); assert.ok(await page.locator('#spans .account-span').count());
    await page.locator('.rail [data-view="map"]').click();
    assert.equal(await box(),initial);
    if(config.artifacts) await page.screenshot({path:config.artifacts+'/map-controls-desktop.png',fullPage:true});
    for(const width of [430,320]) {
      await page.setViewportSize({width,height:740});
      await page.waitForFunction(()=>{const canvas=document.getElementById('map-canvas'); return canvas.dataset.layout===(canvas.clientWidth<390?'stacked':'compact');});
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'No page overflow at '+width+'px');
      await page.locator('#map-canvas [data-concept]').first().focus();
      assert.equal(await page.locator('#map-canvas [data-concept]').first().evaluate(element=>element===document.activeElement),true);
      await page.click('#map-zoom-in'); await page.click('#map-fit');
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'No page overflow after zoom/Fit at '+width+'px');
      if(config.artifacts) await page.screenshot({path:config.artifacts+'/map-controls-'+width+'.png',fullPage:true});
    }
    // The narrow inspector covers the workspace, so its keyboard boundary must
    // prevent focus from reaching visually obscured controls behind it.
    await page.locator('#map-canvas [data-concept]').first().focus(); await page.keyboard.press('Enter');
    await page.locator('#notice').filter({hasText:'Opened the concept account'}).waitFor(); await idle();
    const member=page.locator('#map-canvas [data-member]').first();
    const inspectedId=await member.getAttribute('data-record-id');
    await member.focus(); await page.keyboard.press('Enter');
    await page.locator('#inspector').waitFor({state:'visible'}); await idle();
    assert.equal(await page.locator('#inspector').getAttribute('role'),'dialog');
    assert.equal(await page.locator('#inspector').getAttribute('aria-modal'),'true');
    assert.equal(await page.locator('.app').evaluate(element=>element.inert),true);
    assert.equal(await page.locator('.topbar').evaluate(element=>element.inert),true);
    assert.equal(await page.locator('#correction').evaluate(element=>element.open),false);
    await page.keyboard.press('Shift+Tab');
    assert.equal(await page.locator('#correction summary').evaluate(element=>element===document.activeElement),true,'Backward Tab wraps to the last visible closed-details summary');
    for(const key of ['Shift+Tab','Tab']) {
      for(let count=0;count<12;count++) {
        await page.keyboard.press(key);
        const inside=await page.locator('#inspector').evaluate(element=>element.contains(document.activeElement));
        if(!inside) {
          console.error('Inspector focus escaped:',JSON.stringify(await page.evaluate(()=>({
            keyStep:document.activeElement?.tagName,activeId:document.activeElement?.id,
            activeClass:document.activeElement?.className,
            controls:[...document.getElementById('inspector').querySelectorAll('button,input,textarea,select,summary,a[href],[tabindex="0"]')].map(element=>({
              tag:element.tagName,id:element.id,rectangles:element.getClientRects().length,
              visible:element.checkVisibility?.(),closedDetails:!!element.closest('details:not([open])')
            }))
          }))));
          if(config.artifacts) await page.screenshot({path:config.artifacts+'/inspector-focus-failure.png'});
        }
        assert.equal(inside,true,key+' step '+count+' stays in the narrow inspector');
      }
    }
    await page.locator('#correction summary').focus(); await page.keyboard.press('Enter');
    assert.equal(await page.locator('#correction').evaluate(element=>element.open),true);
    for(const id of ['correct-text','correct-reason','correct-apply']) {
      await page.keyboard.press('Tab');
      assert.equal(await page.evaluate(()=>document.activeElement?.id),id,'Expanded correction controls remain keyboard reachable');
    }
    if(config.artifacts) await page.screenshot({path:config.artifacts+'/map-inspector-320.png'});
    await page.keyboard.press('Escape'); await page.locator('#inspector').waitFor({state:'hidden'});
    assert.equal(await page.locator('.app').evaluate(element=>element.inert),false);
    assert.equal(await page.locator('.topbar').evaluate(element=>element.inert),false);
    assert.equal(await page.evaluate(()=>document.activeElement?.getAttribute('data-record-id')),inspectedId);
    assert.deepEqual(errors,[]);
    console.log('PASS focused graph: repeated zoom controls remain reachable, empty-canvas pan, Fit reset, keyboard account navigation, 430px/320px overflow checks, narrow inspector Tab/Shift+Tab containment and Escape focus return, no JS errors');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exit(1);});
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts', type=Path)
    parser.add_argument('--node', type=Path)
    parser.add_argument('--browser', type=Path)
    parser.add_argument('--playwright-dir', type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--restore-only', action='store_true', help='qualify fresh-process recovery separately without repeating the full journey')
    mode.add_argument('--map-only', action='store_true', help='qualify graph controls and responsive navigation without repeating the full data journey')
    args=parser.parse_args()
    bundled=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
    node=args.node or (bundled/'bin/node.exe' if (bundled/'bin/node.exe').exists() else Path(shutil.which('node') or 'node'))
    browser=args.browser or Path(os.environ.get('PROGRAMFILES(X86)','C:/Program Files (x86)'))/'Microsoft/Edge/Application/msedge.exe'
    module_dir=args.playwright_dir or bundled/'node_modules'
    if not browser.exists(): parser.error('An existing browser is required; specify --browser. No installation is performed.')
    if args.artifacts: args.artifacts.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='research-swss-browser-') as temporary:
        store=ResearchStore(Path(temporary)/'world')
        initialize(store)
        if args.restore_only:
            from research_swss.server import scoped_account, save_exact_scene
            from research_swss.split import save_author_text, correct_meaning
            scoped_account(store, 'concept:identity', 'recovery:concept')
            model=store.get('account:concept:identity')
            selected=store.get(model['data']['members'][0])
            correct_meaning(store, selected['id'], 'Specific intended author meaning, scoped to this assertion.',
                            operation_id='recovery:correction', expected_revision=selected['revision'], reason='Explicit author recovery fixture')
            selected=store.get(selected['id'])
            save_author_text(store, 'author:paragraph', 'My exact paragraph.\nLater contribution.', operation_id='recovery:author')
            save_exact_scene(store, {'model_id':model['id'], 'model_revision':model['revision'], 'selected':selected['id'],
                                    'selected_revision':selected['revision'], 'route':['whole',model['id'],selected['id']]}, 'recovery:scene')
            # A real qualified checked-use receipt is persisted as in the full route.
            from research_swss.tasks import evaluate_task
            evaluate_task(store, {'id':'recovery:witness','operation_id':'recovery:task','mode':'checked',
                          'profile':'research-swss-app/0.1-m1','evaluation_time':100,
                          'selected':['fixture:witness:read','fixture:witness:connect'],
                          'query':{'op':'shared_witness','answer':'same','predicates':['Read','Connect'],
                                   'witness_key':'process','transmission_predicate':'ContentObservedAt'}})
        server=create_server(store,provider=ScriptedProvider())
        thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        env=dict(os.environ,NODE_PATH=str(module_dir),SWSS_BROWSER_TEST=json.dumps({
            'url':server.workspace_url,'browser':str(browser),'artifacts':str(args.artifacts.absolute()) if args.artifacts else None}))
        try: result=subprocess.CompletedProcess([],0) if args.restore_only else subprocess.run([str(node),'-e',MAP_JOURNEY if args.map_only else JOURNEY],env=env,timeout=600)
        finally: server.shutdown(); server.server_close()
        if args.map_only: return result.returncode
        # Verify durable state after browser shutdown through a fresh store instance.
        if result.returncode == 0:
            restored=ResearchStore(store.directory)
            assert restored.get('author:paragraph')['data']['text'].endswith('Later contribution.')
            assert restored.list_records('use')
            # Actual fresh Python server process, same durable world, fresh capability.
            import sys
            process=subprocess.Popen([sys.executable,'-B','-m','research_swss','--world',str(store.directory),'serve','--scripted'],
                                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env,
                                     creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            try:
                first_line=process.stdout.readline().strip()
                if not first_line.startswith('Private workspace: '): raise RuntimeError('Fresh server failed to open the saved world')
                fresh_url=first_line.removeprefix('Private workspace: ')
                selected_scene=restored.get('scene:owner')
                saved_model=restored.get(selected_scene['data']['model_id'],revision=selected_scene['data']['model_revision'])
                saved_selection=selected_scene['data']['selected']
                saved_record=restored.get(saved_selection['id'],revision=saved_selection['revision'])
                fresh_env=dict(env,SWSS_BROWSER_TEST=json.dumps({'url':fresh_url,'browser':str(browser),
                                   'expected_title':saved_model['data']['title'],
                                   'expected_passage':saved_record['data']['text'],
                                   'expected_author':restored.get('author:paragraph')['data']['text'],
                                   'artifacts':str(args.artifacts.absolute()) if args.artifacts else None}))
                resumed=subprocess.run([str(node),'-e',RESTORE_JOURNEY],env=fresh_env,timeout=180)
                if resumed.returncode: return resumed.returncode
            finally:
                process.terminate(); process.wait(timeout=20)
                process.stdout.close(); process.stderr.close()
        return result.returncode


if __name__=='__main__': raise SystemExit(main())
