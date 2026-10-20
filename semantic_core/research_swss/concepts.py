"""Source-grounded, candidate organization of MC research; no semantic identity transfer."""
from pathlib import Path
import json
import re
from .capture import canonical, digest, stable_id, revision, prior_receipt
from .contracts import record

THEMES = {
    'identity': ('Identity and equivalence', 'Which identity or equivalence is justified under which scope?', r'\b(identity|equivalence|join|bisimulation)\b',
        'Identity comparisons require a declared scope and preserved witness bindings. The candidate account connects exact paragraphs about equivalence and joins without establishing that separate records denote the same actor or mechanism.'),
    'state-time': ('State, time and binding', 'Which state, time and witness bindings does a representation preserve?', r'\b(state|temporal|binding|witness)\b',
        'State descriptions retain their time, context and witness bindings. The candidate account relates passages about these distinctions without proving that different representations preserve them interchangeably.'),
    'evidence': ('Evidence, support and provenance', 'What does each evidence source actually warrant?', r'\b(evidence|support|provenance|qualification)\b',
        'Evidence and provenance qualify a conclusion within the admitted source record. A literal copy retains its distinct occurrence and lineage while adding no independent warrant. The account makes no claim of reproduced experiments or exhaustive research coverage.'),
    'task-representation': ('Task-relative representation', 'What must be preserved for this question and observer?', r'\b(task|question|scope|representation|visibility)\b',
        'A representation is organized around its question and observer. The candidate account relates source passages about scope and visibility while keeping their preservation obligations explicit.'),
    'compilation': ('Semantic compilation', 'Where is source meaning preserved, refused or still unimplemented?', r'\b(compiler|compilation|semantic|admission)\b',
        'Semantic compilation connects source wording to declared admission checks and supported operations. These source-linked candidates describe bounded examples; structural validity supplies no proof of general scientific or practitioner success.'),
    'governance': ('Governance and research decisions', 'Which decisions select meaning, and which proposals remain open?', r'\b(decision|ballot|governance|unratified|proposal|candidate)\b',
        'A proposal and a ratified decision have different authority. The candidate account preserves those statuses and keeps open policy questions visible without selecting a new governing rule.'),
}

NOMINATION_POLICY = 'complete-source-paragraphs/2'


def _paragraphs(text):
    for match in re.finditer(r'\S.*?(?=\r?\n[ \t]*\r?\n|\Z)',text,re.S):
        start,end=match.span()
        passage=text[start:end].rstrip()
        end=start+len(passage)
        if not 60 <= len(passage) <= 3000:
            continue
        if passage.startswith(('#','|','```','import ','from ','def ','class ','{','[')):
            continue
        if re.match(r'(?:Attempt|Run|Execute|Install|Start|Read|Open)\b',passage,re.I):
            continue
        if re.match(r'-?\s*\*\*(?:Location|Type / authority|Inspected|Raw SHA|CRLF-to-LF SHA)',passage,re.I):
            continue
        if re.search(r'<(?:html|script|style|div|p|span|a|table|!DOCTYPE)\b',passage,re.I):
            continue
        if not re.search(r'[.!?][\"\'\)\]`]*$',passage):
            continue
        yield start,end,passage


def nominate_memberships(source_records, *, max_per_theme=16):
    """Complete-paragraph nomination. Candidates confer no equivalence/warrant.

    A finite result budget may omit eligible passages; seed ingestion disables
    that cap and explicitly accounts for captured-but-unplaced source versions.
    """
    proposals = {key: [] for key in THEMES}
    for source in source_records:
        text = source['data']['text']
        path=source['data'].get('metadata',{}).get('path','')
        if Path(path).suffix.lower() in ('.html','.htm','.json','.py','.js','.cjs','.ts','.ttl'):
            continue
        paragraphs=list(_paragraphs(text))
        for key, (_, _, pattern, _) in THEMES.items():
            if max_per_theme is not None and len(proposals[key]) >= max_per_theme:
                continue
            chosen = None
            for start,end,passage in paragraphs:
                if not re.search(pattern,passage,re.I):
                    continue
                if key=='identity':
                    semantic_terms=r'\b(equivalence|equivalent|joins?|bisimulation|aliases?|normalization|witness|behavior|maneuvers?|entity|mechanisms?|MC-required|identity cases|identity policies)\b'
                    semantic_context=re.sub(r'Maneuver Calculus','',passage,flags=re.I)
                    if not re.search(semantic_terms,semantic_context,re.I):
                        continue
                    if re.search(r'\b(?:byte|runtime|version|artifact) identity\b',passage,re.I) and not re.search(r'\b(equivalence|equivalent|joins?|mechanisms?|aliases?|canonical|bisimulation)\b',semantic_context,re.I):
                        continue
                chosen=(start,end)
                break
            if chosen is None:
                continue
            start,end = chosen
            proposals[key].append({'source_id': source['id'], 'source_revision':source['revision'], 'text':text[start:end],
                'anchor':{'kind':'character_range','start':start,'end':end,'coordinate':'Unicode code points, zero-based, end-exclusive','sha256':digest(text[start:end].encode('utf-8'))},
                'role':source['data'].get('metadata',{}).get('role','source_statement'),'status':'candidate',
                'rationale':'Complete exact source paragraph addresses the organizing question; nomination does not establish equivalence, truth or independent warrant.'})
    return proposals


def ingest_corpus_fixture(store, fixture_dir=None, *, operation_id='initial-corpus', access=('owner',), actor='owner'):
    fixture_dir = Path(fixture_dir) if fixture_dir else Path(__file__).parent/'fixtures'/'mc_repos'
    raw_catalog = (fixture_dir/'catalog.json').read_bytes()
    catalog = json.loads(raw_catalog)
    request_digest = digest(canonical({'catalog':digest(raw_catalog),'nomination_policy':NOMINATION_POLICY,'access':list(access),'actor':actor}))
    existing = prior_receipt(store, operation_id)
    if existing is not None:
        if existing['metadata'].get('corpus_request_digest') != request_digest:
            raise ValueError('Corpus operation identity collision')
        return {'receipt':existing,'model_id':'model:mc-program','corpus_id':'corpus:mc-local'}
    records, by_source = [], {}
    for member in catalog['members']:
        data = dict(member)
        data.pop('id')
        data['root'] = member.get('snapshot',{}).get('root',member['label'])
        data['manifest'] = member.get('snapshot',{}).get('manifest',[])
        records.append(record('repository',member['id'],data,access=access,actor=actor,revision=revision(operation_id,member['id'])))
    repository_revisions = {x['id']:x['revision'] for x in records}
    for source in catalog['sources']:
        raw = (fixture_dir/'blobs'/source['sha256']).read_bytes()
        if digest(raw) != source['sha256']:
            raise ValueError('Corpus original-byte digest mismatch')
        sid=source['id']
        data={'text':raw.decode('utf-8','replace'),'blob':store.put_blob(raw),'origin':source['origin'],'inspected_extent':source['inspected_extent'],'lineage':source['lineage'],'metadata':{k:v for k,v in source.items() if k not in ('id','origin','inspected_extent','lineage')}}
        item=record('source',sid,data,refs=[repository_revisions[source['repository_id']]],access=access,actor=actor,revision=revision(operation_id,sid))
        records.append(item)
        by_source[sid]=item
        oid=stable_id('occurrence',source['repository_id']+'\0'+source['path']+'\0'+source['sha256'])
        records.append(record('occurrence',oid,{'source_id':sid,'source_revision':item['revision'],'repository_id':source['repository_id'],'snapshot':repository_revisions[source['repository_id']],'path':source['path'],'anchor':{'kind':'bytes','start':0,'end':len(raw),'sha256':source['sha256']},'lineage':source['lineage']},refs=[item['revision'],repository_revisions[source['repository_id']]],access=access,actor=actor,revision=revision(operation_id,oid)))
    # Balance nomination across primary sources, governing/candidate collections and copies.
    eligible = sorted(by_source.values(), key=lambda x: (x['data']['metadata'].get('role')=='historical_worktree',x['data']['metadata'].get('role')=='mirror',str(x['data']['origin'])))
    proposals=nominate_memberships(eligible, max_per_theme=None)
    concept_records=[]
    source_coverage={sid: {'source_id':sid,'repository_id':source['data']['metadata']['repository_id'],'path':source['data']['metadata']['path'],'state':'captured_unplaced','concept_ids':[],'reason':'No complete prose paragraph qualifies under the bounded lexical policy; no semantic extraction of code, JSON or HTML.'} for sid,source in by_source.items()}
    for key,(label,question,_,account) in THEMES.items():
        assertions=[]
        facets=[]
        seen_passages={}
        copied_source_refs=[]
        for proposal in proposals[key]:
            source=by_source[proposal['source_id']]
            lineage=source['data'].get('lineage',{})
            literal_key=(source['data']['blob'],proposal['anchor']['sha256'])
            coverage=source_coverage[source['id']]
            coverage['concept_ids'].append('concept:'+key)
            if literal_key in seen_passages:
                shared=seen_passages[literal_key]
                facets.append({'member_id':shared['id'],'source_id':source['id'],'source_revision':source['revision'],'repository_id':source['data']['metadata']['repository_id'],'anchor':proposal['anchor'],'role':'literal_occurrence','status':'candidate','rationale':'Same preserved bytes and passage: occurrence linked to a shared candidate reading, with original source/version context retained. Byte identity does not prove shared authorship or confer independent warrant.','lineage':lineage})
                copied_source_refs.append(source['revision'])
                if coverage['state']!='candidate_mapped':
                    coverage['state']='literal_occurrence_linked'
                coverage['reason']='Shared candidate reading with distinct exact source occurrence and context; no additional independent warrant.'
                continue
            aid=stable_id('assertion',key+'\0'+source['id']+'\0'+proposal['anchor']['sha256'])
            data={k:proposal[k] for k in ('text','role','status','source_id','anchor')}
            data['source_revision']=source['revision']
            data['scope']={'source_revision':source['revision'],'repository_id':source['data']['metadata']['repository_id'],'mapping':'organizational candidate only','independent_warrant':False}
            assertion=record('assertion',aid,data,refs=[source['revision']],access=access,actor=actor,revision=revision(operation_id,aid))
            records.append(assertion)
            assertions.append(assertion)
            seen_passages[literal_key]=assertion
            coverage['state']='candidate_mapped'
            coverage['reason']='At least one complete exact paragraph is an organizational candidate; not comprehensive semantic mapping.'
            facets.append({'member_id':aid,'repository_id':source['data']['metadata']['repository_id'],'role':proposal['role'],'rationale':proposal['rationale'],'status':'candidate','lineage':lineage})
        cid='concept:'+key
        concept=record('concept',cid,{'label':label,'question':question,'members':[a['id'] for a in assertions],'facets':{'meanings':facets,'mapping':'organization-only; no equivalence or theorem transfer','coverage':'selected grounded passages; remaining source extent uninspected','nomination_policy':NOMINATION_POLICY}},refs=list(dict.fromkeys([a['revision'] for a in assertions]+copied_source_refs)),access=access,actor=actor,revision=revision(operation_id,cid))
        records.append(concept)
        concept_records.append((concept,assertions,account))
    corpus_id='corpus:mc-local'
    corpus=record('corpus',corpus_id,{'members':[m['id'] for m in catalog['members']],'coverage':catalog['scope'],'source_mapping_coverage':list(source_coverage.values()),'nomination_policy':NOMINATION_POLICY,'observed_date':catalog['observed_date'],'discovery_roots':catalog['discovery_roots'],'discovery_gaps':catalog['discovery_gaps'],'excluded_repositories':catalog['excluded_repositories'],'associated_artifacts':catalog['associated_artifacts'],'catalog_blob':store.put_blob(raw_catalog)},refs=list(repository_revisions.values())+[s['revision'] for s in by_source.values()],access=access,actor=actor,revision=revision(operation_id,corpus_id))
    records.append(corpus)
    model_id='model:mc-program'
    spans=[]
    model_refs=[corpus['revision']]
    for concept,assertions,account in concept_records:
        bindings=[a['revision'] for a in assertions]
        spans.append({'id':'account:'+concept['id'],'text':account,'bindings':bindings,'status':'candidate','origin':'authored engineering fixture synthesis; not generated or scientifically approved'})
        model_refs.extend(bindings+[concept['revision']])
    model=record('model',model_id,{'title':'MC synthetic examples: meaning, preservation and evidence' if catalog.get('fixture_kind')=='synthetic_research_examples' else 'MC research: meaning, preservation and evidence','question':'How do the MC sources preserve meaning and qualify useful decisions across their different scopes?','members':[c['id'] for c,_,_ in concept_records],'spans':spans,'bridges':[],'distinctions':[],'next_actions':['Inspect a scoped meaning and its exact source occurrence.','Keep candidate, implementation, audit and governing authority separate.'],'coverage':catalog['scope'],'fixture_kind':catalog.get('fixture_kind','authored_grounded_candidate_account')},refs=list(dict.fromkeys(model_refs)),access=access,actor=actor,revision=revision(operation_id,model_id))
    records.append(model)
    receipt=store.commit(operation_id,records,expected_head=store.head,actor=actor,metadata={'corpus_request_digest':request_digest,'fixture':catalog.get('fixture_kind','authored_corpus'),'nomination_policy':NOMINATION_POLICY,'source_count':len(by_source),'registry_count':len(catalog['members'])})
    return {'receipt':receipt,'model_id':model_id,'corpus_id':corpus_id}
