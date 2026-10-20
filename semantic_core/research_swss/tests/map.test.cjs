const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../static/map.js'), 'utf8');
const modulePromise = import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));

const concept = (id, label = id) => ({id, revision: 'concept-r:' + id, data: {label, question: 'Which source scope?', members: ['a']}});
const member = (id, revision = 'pinned:' + id, text = 'Exact source statement ' + id) =>
  ({id, revision, data: {text, role: 'source_statement', status: 'candidate'}});
const model = (id, members) => ({id, revision: 'model-r', data: {title: 'Current research question', question: 'Which meaning is justified?', members}});

test('overview projects authorized declared question areas with organizational connections only', async () => {
  const {projectMap} = await modulePromise;
  const state = {model: model('model:mc-program', ['concept:identity', 'concept:evidence', 'concept:governance']),
    concepts: [concept('concept:identity'), concept('concept:governance'), concept('concept:unrelated')],
    assertions: [member('secret')], bridges: [{id: 'unsupported', data: {source: 'secret'}}]};
  const result = projectMap(state);
  assert.deepEqual(result.nodes.map(n => n.id), ['model:mc-program', 'concept:identity', 'concept:governance']);
  assert.equal(result.total, 2);
  assert.equal(result.edges.length, 2);
  for (const edge of result.edges) {
    assert.equal(edge.kind, 'organizational'); assert.equal(edge.label, 'question area');
    assert.equal(edge.source, 'model:mc-program');
  }
  assert.match(result.qualification, /do not establish equivalence, support, or entailment/);
});

test('account members retain exact pinned revisions and cannot fall back to latest assertions', async () => {
  const {projectMap} = await modulePromise;
  const result = projectMap({model: model('account:identity', ['a', 'b', 'absent']),
    members: [member('b'), member('a', 'old-exact-a'), member('not-a-member')],
    assertions: [member('a', 'new-a'), member('absent')]});
  assert.deepEqual(result.nodes.slice(1).map(n => [n.id, n.revision]), [['a', 'old-exact-a'], ['b', 'pinned:b']]);
  assert.equal(result.total, 2);
  assert.equal(projectMap({model: model('account:identity', ['a']), assertions: [member('a')]}).total, 0);
  assert.ok(result.edges.every(e => e.kind === 'organizational' && e.label === 'account member'));
});

test('large scopes have an explicit display cap without losing authorized total or mutating the scene', async () => {
  const {projectMap} = await modulePromise;
  const members = Array.from({length: 13}, (_, index) => member('a' + index));
  const state = {model: model('account:identity', members.map(m => m.id)), members};
  const before = JSON.stringify(state);
  const result = projectMap(state);
  assert.equal(result.displayed, 8); assert.equal(result.total, 13); assert.equal(result.nodes.length, 9);
  assert.equal(result.summary, '8 of 13 authorized account members shown');
  assert.equal(JSON.stringify(state), before);
  for (const node of result.nodes) {
    assert.ok(node.x >= 0 && node.x + node.width <= 1000);
    assert.ok(node.y >= 0 && node.y + node.height <= 560);
  }
});

test('narrow maps retain readable node widths instead of shrinking a desktop diagram', async () => {
  const {projectMap} = await modulePromise;
  const state = {model: model('account:identity', ['a', 'b', 'c']), members: ['a', 'b', 'c'].map(id => member(id))};
  const narrow = projectMap(state, 288);
  assert.equal(narrow.layout, 'stacked'); assert.equal(narrow.width, 288);
  assert.ok(narrow.nodes.every(node => node.width === 256));
  assert.ok(narrow.nodes[0].y < narrow.nodes[1].y);
  assert.ok(narrow.nodes[1].y < narrow.nodes[2].y);
  assert.ok(narrow.height > 560);
  const compact = projectMap(state, 480);
  assert.equal(compact.layout, 'compact');
  assert.equal(compact.nodes[1].y, compact.nodes[2].y);
  assert.ok(compact.nodes[1].x < compact.nodes[2].x);
  for (const scene of [narrow, compact]) for (const node of scene.nodes) {
    assert.ok(node.x >= 0 && node.x + node.width <= scene.width);
    assert.ok(node.y >= 0 && node.y + node.height <= scene.height);
  }
});

class Element {
  constructor(tagName, ownerDocument) {
    this.tagName = tagName; this.ownerDocument = ownerDocument; this.attributes = {}; this.children = []; this.listeners = {};
  }
  setAttribute(name, value) {this.attributes[name] = value;}
  append(...children) {this.children.push(...children);}
  replaceChildren(...children) {this.children = children;}
  addEventListener(name, callback) {this.listeners[name] = callback;}
  set innerHTML(_) {throw new Error('Source text must never be interpreted as markup');}
}
const fakeDocument = {createElement(tag) {return new Element(tag, this);}, createElementNS(_, tag) {return new Element(tag, this);}};
const descendants = element => [element, ...element.children.flatMap(descendants)];

test('rendering preserves hostile wording as inert text and keyboard actions inspect the exact revision', async () => {
  const {renderMap} = await modulePromise;
  const text = '<script>alert(1)</script> & a source statement';
  const state = {model: model('account:identity', ['a']), members: [member('a', 'old-exact', text)]};
  const container = new Element('div', fakeDocument), opened = [];
  const result = renderMap(container, state, {onInspect: (...args) => opened.push(args), onAccount: (...args) => opened.push(args)});
  assert.equal(result.nodes[1].title, text);
  const tree = descendants(container);
  assert.ok(tree.some(element => element.textContent?.includes('<script>')));
  assert.ok(tree.every(element => element.tagName !== 'script'));
  assert.doesNotMatch(source, /\.innerHTML|eval\(|new Function/);
  const memberButton = tree.find(element => element.attributes['data-record-id'] === 'a');
  assert.equal(memberButton.attributes.role, 'button'); assert.equal(memberButton.attributes.tabindex, '0');
  let prevented = 0;
  memberButton.listeners.keydown({key: 'Enter', preventDefault() {prevented++;}});
  memberButton.listeners.keydown({key: ' ', preventDefault() {prevented++;}});
  memberButton.listeners.keydown({key: 'ArrowRight', preventDefault() {prevented++;}});
  memberButton.listeners.click();
  assert.equal(prevented, 2); assert.deepEqual(opened, [['a', 'old-exact'], ['a', 'old-exact'], ['a', 'old-exact']]);
  const accountButton = tree.find(element => element.attributes['data-record-id'] === 'account:identity');
  accountButton.listeners.click();
  assert.deepEqual(opened.at(-1), ['account:identity', 'model-r']);
});

test('an empty projection is truthful and can replace a previous map without generating work', async () => {
  const {renderMap} = await modulePromise;
  const container = new Element('div', fakeDocument);
  container.append(new Element('old', fakeDocument));
  const result = renderMap(container, {});
  assert.equal(result.kind, 'empty'); assert.equal(result.nodes.length, 0);
  assert.equal(container.children.length, 2);
  assert.equal(container.children[1].children[0].textContent, 'No authorized account is open.');
});
