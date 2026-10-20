const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root=path.join(__dirname,'../static');
const source=fs.readFileSync(path.join(root,'scene.js'),'utf8');
const projections=import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));

test('fixture and scripted assembly never masquerade as live synthesis',async()=>{
  const {accountLabel}=await projections;
  assert.match(accountLabel({data:{fixture_kind:'fixture'}},{}),/Authored grounded candidate/);
  assert.match(accountLabel({data:{generation_id:'g'}},{kind:'scripted_test_double'}),/Scripted test double/);
  assert.match(accountLabel({data:{fixture_kind:'captured_question_area'}},{}),/Separate captured question/);
});
test('exact source wording remains inert text and selected member order is stable',async()=>{
  const {exactPresentation,memberRecords}=await projections;
  const text='<img src=x onerror="alert(1)">\n exact';
  assert.equal(exactPresentation({revision:'v',type:'assertion',data:{text,status:'candidate'}}).text,text);
  assert.deepEqual(memberRecords({data:{members:['b']}},[{id:'a'},{id:'b'}]),[{id:'b'}]);
  const app=fs.readFileSync(path.join(root,'app.js'),'utf8');
  assert.doesNotMatch(app,/\.innerHTML|eval\(|new Function/);
  assert.match(app,/textContent/); assert.match(app,/history\.replaceState/);
  assert.match(app,/X-SWSS-Capability/);
});
test('witness branches use declared persisted IDs and explicit withdrawal',async()=>{
  const {taskChoice}=await projections;
  assert.deepEqual(taskChoice('shared','checked').selected,['fixture:witness:read','fixture:witness:connect']);
  assert.deepEqual(taskChoice('separate','hypothetical').withdraw,['fixture:witness:read']);
  assert.equal(taskChoice('shared','checked').withdraw,undefined);
});
test('linear route, author surface and split preview are first-class controls',()=>{
  const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
  for(const id of ['linear','whole','back','author-text','split-preview','inspector','task-mode','capture-text','saved-account','open-saved']) assert.match(html,new RegExp('id="'+id+'"'));
  assert.match(html,/aria-live="polite"/); assert.match(html,/Skip to the working account/);
});
