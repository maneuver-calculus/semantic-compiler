/* A generation-free view of the server's authorized, revision-pinned scene.
 * Connections are membership/navigation only; they add no semantic warrants. */
const SVG = 'http://www.w3.org/2000/svg';
const QUESTION_AREAS = [
  'concept:identity', 'concept:state-time', 'concept:evidence',
  'concept:task-representation', 'concept:compilation', 'concept:governance',
];
const QUALIFICATION = 'Connections organize this question. They do not establish equivalence, support, or entailment.';

function plain(value, fallback = '') {
  return typeof value === 'string' ? value : fallback;
}
function human(value, fallback) {
  return plain(value, fallback).replace(/_/g, ' ');
}

/** The only input records used are those supplied by the authorized scene API.
 * In particular, a missing pinned member is never filled from latest assertions. */
export function projectMap(state = {}, viewportWidth = 1000) {
  const width = viewportWidth > 0 && viewportWidth < 620 ? Math.max(260, Math.round(viewportWidth)) : 1000;
  const layout = width === 1000 ? 'wide' : width < 390 ? 'stacked' : 'compact';
  const model = state.model;
  if (!model?.id || !model.data) {
    return {kind: 'empty', nodes: [], edges: [], displayed: 0, total: 0, width, height: 280, layout,
      summary: 'No authorized account is open.', qualification: QUALIFICATION};
  }
  const memberIds = new Set(model.data.members || []);
  const overview = model.id === 'model:mc-program';
  const center = {id: model.id, revision: model.revision, kind: 'account',
    title: plain(model.data.title, 'Current question'),
    description: plain(model.data.question), kicker: 'CURRENT QUESTION',
    meta: 'Open the working account', x: 370, y: 216, width: 260, height: 128};
  let records;
  if (overview) {
    const concepts = new Map((state.concepts || []).map(record => [record.id, record]));
    records = QUESTION_AREAS.filter(id => memberIds.has(id) && concepts.has(id)).map(id => concepts.get(id));
  } else {
    const pinned = new Map((state.members || []).filter(record => record.revision && record.data).map(record => [record.id, record]));
    records = [...memberIds].filter(id => pinned.has(id)).map(id => pinned.get(id));
  }
  const visible = records.slice(0, overview ? 6 : 8);
  const rows = Math.max(1, Math.ceil(visible.length / 2));
  const height = overview ? 126 : 110;
  const firstY = rows === 1 ? 280 - height / 2 : rows === 2 ? 105 : rows === 3 ? 28 : 16;
  const lastY = rows === 1 ? firstY : rows === 2 ? 345 : 560 - firstY - height;
  const step = rows > 1 ? (lastY - firstY) / (rows - 1) : 0;
  const nodes = [center, ...visible.map((record, index) => {
    const left = index < rows;
    const row = left ? index : index - rows;
    const status = human(record.data.status, 'candidate');
    return {id: record.id, revision: record.revision,
      kind: overview ? 'concept' : 'member',
      title: overview ? plain(record.data.label, record.id) : plain(record.data.text, 'Inspect exact source wording'),
      description: overview ? plain(record.data.question) : '',
      kicker: overview ? 'QUESTION AREA' : human(record.data.role, 'source assertion'),
      status,
      meta: overview ? `${(record.data.members || []).length} scoped readings` : `${status} · exact revision`,
      x: left ? 24 : 716, y: firstY + row * step, width: 260, height,
    };
  })];
  let canvasHeight = 560;
  if (layout === 'wide' && overview && visible.length === 6) {
    // A loose ring leaves the question at the center without suggesting ranks.
    const ring = [[48, 34], [20, 222], [139, 408], [698, 30], [720, 223], [628, 411]];
    nodes.slice(1).forEach((node, index) => { [node.x, node.y] = ring[index]; });
  } else if (layout !== 'wide') {
    const columns = layout === 'stacked' ? 1 : 2;
    center.width = Math.min(320, width - 32); center.x = (width - center.width) / 2; center.y = 16;
    const sideWidth = (width - 32 - (columns - 1) * 16) / columns;
    const sideHeight = overview ? 132 : 110;
    nodes.slice(1).forEach((node, index) => {
      node.x = 16 + (index % columns) * (sideWidth + 16);
      node.y = 202 + Math.floor(index / columns) * (sideHeight + 28);
      node.width = sideWidth; node.height = sideHeight;
    });
    canvasHeight = visible.length ? 202 + Math.ceil(visible.length / columns) * (sideHeight + 28) - 12 : 176;
  }
  const edges = nodes.slice(1).map(node => ({source: center.id, target: node.id,
    kind: 'organizational', label: overview ? 'question area' : 'account member'}));
  return {kind: overview ? 'overview' : 'members', nodes, edges, width, height: canvasHeight, layout,
    displayed: visible.length, total: records.length,
    summary: overview ? `${visible.length} question areas · organization only`
      : `${visible.length} of ${records.length} authorized account members shown`,
    qualification: QUALIFICATION};
}

function svgNode(document, tag, attributes = {}, text) {
  const element = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, String(value));
  if (text !== undefined) element.textContent = text;
  return element;
}

// Manual wrapping keeps source wording inert and bounds its visual footprint.
function wrap(text, limit, maxLines) {
  const words = plain(text).trim().split(/\s+/).filter(Boolean);
  const lines = [];
  let line = '';
  while (words.length && lines.length < maxLines) {
    const word = words.shift();
    if (line && line.length + word.length + 1 > limit) {
      lines.push(line);
      line = '';
      words.unshift(word);
      continue;
    }
    if (word.length > limit) {
      if (line) { lines.push(line); line = ''; }
      if (lines.length >= maxLines) { words.unshift(word); break; }
      lines.push(word.slice(0, limit - 1) + '…');
    } else line += (line ? ' ' : '') + word;
  }
  if (line && lines.length < maxLines) lines.push(line);
  if (words.length && lines.length) lines[lines.length - 1] = lines[lines.length - 1].replace(/[.,;:…]?$/, '…');
  return lines;
}

function lines(document, parent, text, {x, y, limit, count = 2, lineHeight = 17, className}) {
  const element = svgNode(document, 'text', {x, y, class: className});
  for (const [index, line] of wrap(text, limit, count).entries()) {
    element.append(svgNode(document, 'tspan', {x, dy: index ? lineHeight : 0}, line));
  }
  parent.append(element);
}

/** Render with standard inert SVG/HTML nodes. The parent owns callback errors
 * and persistence; opening this projection itself performs no write or request. */
export function renderMap(container, state, {onConcept, onInspect, onAccount} = {}) {
  const projection = projectMap(state, container.clientWidth || 1000);
  const document = container.ownerDocument;
  const svg = svgNode(document, 'svg', {viewBox: `0 0 ${projection.width} ${projection.height}`, class: `concept-map concept-map--${projection.layout}`,
    role: 'group', 'aria-label': 'Conceptual map. ' + projection.summary});
  svg.append(svgNode(document, 'title', {}, 'Research question and its scoped connections'));
  svg.append(svgNode(document, 'desc', {}, projection.qualification));
  const edgeLayer = svgNode(document, 'g', {class: 'map-edges', 'aria-hidden': 'true'});
  if (projection.layout === 'wide') {
    for (const radius of [170, 246]) edgeLayer.append(svgNode(document, 'circle', {class: 'map-guide', cx: 500, cy: 280, r: radius}));
  }
  const byId = new Map(projection.nodes.map(node => [node.id, node]));
  for (const edge of projection.edges) {
    const source = byId.get(edge.source), target = byId.get(edge.target);
    const sourceCX = source.x + source.width / 2, sourceCY = source.y + source.height / 2;
    const targetCX = target.x + target.width / 2, targetCY = target.y + target.height / 2;
    const left = targetCX < sourceCX, below = targetCY > sourceCY;
    const vertical = Math.abs(targetCY - sourceCY) > Math.abs(targetCX - sourceCX) * .7;
    const startX = vertical ? sourceCX : left ? source.x : source.x + source.width;
    const endX = vertical ? targetCX : left ? target.x + target.width : target.x;
    const startY = vertical ? below ? source.y + source.height : source.y : sourceCY;
    const endY = vertical ? below ? target.y : target.y + target.height : targetCY;
    const midX = (startX + endX) / 2, midY = (startY + endY) / 2;
    const route = projection.layout === 'stacked'
      ? `M ${sourceCX} ${source.y + source.height} C ${sourceCX} 168, 7 168, 7 182 L 7 ${targetCY - 10} Q 7 ${targetCY}, ${target.x} ${targetCY}`
      : vertical ? `M ${startX} ${startY} C ${startX} ${midY}, ${endX} ${midY}, ${endX} ${endY}`
      : `M ${startX} ${startY} C ${midX} ${startY}, ${midX} ${endY}, ${endX} ${endY}`;
    edgeLayer.append(svgNode(document, 'path', {class: 'map-edge', d: route}));
    if (projection.layout === 'wide') edgeLayer.append(svgNode(document, 'text', {class: 'map-edge-label',
      x: midX, y: midY - 8, 'text-anchor': 'middle'}, edge.label));
  }
  if (projection.layout !== 'wide' && projection.edges.length) edgeLayer.append(svgNode(document, 'text',
    {class: 'map-edge-label', x: projection.width / 2, y: 182, 'text-anchor': 'middle'},
    projection.kind === 'overview' ? 'question areas · organization only' : 'account members · organization only'));
  svg.append(edgeLayer);
  for (const item of projection.nodes) {
    const accessibleName = item.kind === 'account' ? 'Read account: ' + item.title
      : item.kind === 'concept' ? 'Open question area: ' + item.title
      : 'Inspect ' + item.kicker + ': ' + item.title.slice(0, 180) + '. ' + item.status + '. Revision ' + item.revision;
    const group = svgNode(document, 'g', {class: `map-node map-node--${item.kind}`,
      role: 'button', tabindex: '0', 'aria-label': accessibleName,
      'data-record-id': item.id, 'data-revision': item.revision || ''});
    if (item.kind === 'concept') group.setAttribute('data-concept', item.id);
    if (item.kind === 'member') group.setAttribute('data-member', item.id);
    group.append(svgNode(document, 'title', {}, accessibleName));
    group.append(svgNode(document, 'rect', {class: 'map-node-shell', x: item.x, y: item.y,
      width: item.width, height: item.height, rx: 13}));
    group.append(svgNode(document, 'circle', {class: 'map-node-dot', cx: item.x + 18, cy: item.y + 20, r: 3}));
    lines(document, group, item.kicker, {x: item.x + 29, y: item.y + 23, limit: Math.floor((item.width - 46) / 6), count: 1, className: 'map-node-kicker'});
    lines(document, group, item.title, {x: item.x + 17, y: item.y + 45, limit: Math.floor((item.width - 34) / 7.3), className: 'map-node-title'});
    if (item.description) lines(document, group, item.description,
      {x: item.x + 17, y: item.y + 80, limit: Math.floor((item.width - 34) / 5.8), lineHeight: 14, className: 'map-node-description'});
    lines(document, group, item.meta, {x: item.x + 17, y: item.y + item.height - 13,
      limit: Math.floor((item.width - 34) / 5.8), count: 1, className: 'map-node-meta'});
    const activate = () => {
      if (item.kind === 'account') onAccount?.(item.id, item.revision);
      else if (item.kind === 'concept') onConcept?.(item.id);
      else onInspect?.(item.id, item.revision);
    };
    group.addEventListener('click', activate);
    group.addEventListener('keydown', event => {
      if (event.key === 'Enter' || event.key === ' ') {event.preventDefault(); activate();}
    });
    svg.append(group);
  }
  const note = document.createElement('div'); note.className = 'map-scope-note';
  for (const [className, text] of [['map-summary', projection.summary], ['map-qualification', projection.qualification]]) {
    const span = document.createElement('span'); span.className = className; span.textContent = text; note.append(span);
  }
  container.setAttribute('data-layout', projection.layout);
  container.replaceChildren(svg, note);
  return projection;
}
