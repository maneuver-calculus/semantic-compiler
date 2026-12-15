"""Declared state history; JSON integration facts never redefine MC vocabulary.

An explicit finite order relates OrderKey nodes of one source/ordering. Native
clock bindings are exact pairs, not an implicit Unix clock. Threading reuses
source ConditionState identities. Withdrawal removes only the named source's
support during compilation; history and prior snapshots remain append-only.
"""
from collections import defaultdict
from rdflib import Graph, Literal, Namespace, RDF, URIRef
from .producer_support import fields, iri, timestamp, envelope
from .required_sets import reachable
from .temporal import qualify_state, S

M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')


def _integer(value):
    if type(value) is not int:
        raise ValueError('native time must be an explicit integer')


def validate_input(item):
    fields(item, {'kind','id','orders','clock','threadings','uses','withdrawals',
                  'consumption_history_complete'})
    if item['kind'] != 'state_lifecycle': raise ValueError('invalid lifecycle kind')
    iri(item['id'])
    if type(item['consumption_history_complete']) is not bool:
        raise ValueError('consumption history completeness must be explicit')
    for key in ('orders','clock','threadings','uses','withdrawals'):
        if not isinstance(item[key],list): raise ValueError(key+' must be a list')
    for order in item['orders']:
        fields(order, {'ordering','source','before'})
        iri(order['ordering']); iri(order['source'])
        if not isinstance(order['before'],list): raise ValueError('before must be a list')
        for pair in order['before']:
            if not isinstance(pair,list) or len(pair)!=2: raise ValueError('before requires key pairs')
            for key in pair: iri(key)
    for clock in item['clock']:
        fields(clock, {'native_time','at_time'})
        _integer(clock['native_time']); timestamp(clock['at_time'])
    for threading in item['threadings']:
        fields(threading, {'id','record','at','effects','role_bindings'})
        iri(threading['id']); iri(threading['record']); _integer(threading['at'])
        _roles(threading['role_bindings'])
        if not isinstance(threading['effects'],list): raise ValueError('effects must be a list')
        for effect in threading['effects']:
            fields(effect, {'pattern','fact'}); iri(effect['pattern']); iri(effect['fact'])
    for use in item['uses']:
        fields(use, {'id','at','record','fact','pattern','role_bindings'})
        for name in ('id','record','fact','pattern'): iri(use[name])
        _integer(use['at']); _roles(use['role_bindings'])
    for withdrawal in item['withdrawals']:
        fields(withdrawal, {'source_id','at','reason'})
        _integer(withdrawal['at'])
        if not all(isinstance(withdrawal[n],str) and withdrawal[n].strip() for n in ('source_id','reason')):
            raise ValueError('withdrawal needs a source ID and reason')


def _roles(roles):
    if not isinstance(roles,dict): raise ValueError('role_bindings must be an object')
    for role, entity in roles.items(): iri(role); iri(entity)


def normalize_role_bindings(graph, bindings):
    """Resolve instance names without letting alias insertion order choose a binding."""
    from .admission import instance_identity_map
    _roles(bindings)
    identities=instance_identity_map(graph)
    result={}
    for role,entity in bindings.items():
        role=str(identities.get(iri(role),iri(role)))
        entity=str(identities.get(iri(entity),iri(entity)))
        if role in result and result[role]!=entity:
            raise ValueError('role alias bindings conflict for one semantic role')
        result[role]=entity
    return result


def satisfies(graph, fact, pattern, role_bindings=None):
    from .admission import instance_identity_map
    identities=instance_identity_map(graph)
    identify=lambda node:identities.get(node,node)
    if (fact,RDF.type,S.ConditionState) not in graph or (pattern,RDF.type,S.ConditionPattern) not in graph:
        return False
    variables = {identify(n) for n in graph.objects(fact,S['condition.variable'])}
    if not variables.intersection(identify(n) for n in graph.objects(pattern,S['pattern.variable'])): return False
    roles = {identify(n) for n in graph.objects(pattern,S['pattern.role'])}
    if role_bindings is not None and roles:
        bound={iri(role):iri(entity) for role,entity in normalize_role_bindings(graph,role_bindings).items()}
        entities = {identify(n) for n in graph.objects(fact,S['condition.entity'])}
        if any(role not in bound or bound[role] not in entities for role in roles):
            return False
    for operator in graph.objects(pattern,S['pattern.operator']):
        relation = {S['operator.dominates']:S['order.dominates'],S['operator.subsumes']:S['order.subsumes']}.get(operator)
        for held in graph.objects(fact,S['condition.value']):
            values = reachable(graph,held,relation) if relation else {held}
            if operator in (S['operator.equals'],S['operator.dominates'],S['operator.subsumes']):
                if {identify(n) for n in values}.intersection(identify(n) for n in graph.objects(pattern,S['pattern.required_value'])): return True
    return False


def available(graph, record, state_facts, role_bindings, *, allow_incomplete=False):
    from .admission import instance_identity_map
    from .scopes import incomplete_preconditions
    identities=instance_identity_map(graph)
    if (record,RDF.type,M.Record) not in graph: return False
    if not allow_incomplete and incomplete_preconditions(graph, record): return False
    for clause in graph.objects(record,M['record.precondition_clause']):
        patterns = list({identities.get(n,n) for n in graph.objects(clause,S['clause.pattern'])})
        if len(patterns)!=1 or not any(satisfies(graph,f,patterns[0],role_bindings) for f in state_facts):
            return False
    return True


def _plan(graph, bindings):
    plan = {'before':set(), 'threaded_at':{}, 'consumed':{}, 'history_complete':False}
    from .admission import instance_identity_map
    identities = instance_identity_map(graph)
    identify = lambda node: identities.get(node,node)
    aliases = defaultdict(set)
    for fact in graph.subjects(RDF.type,S.ConditionState):
        aliases[str(identities.get(fact,fact))].add(str(fact))
    plan['aliases'] = {name:group for group in aliases.values() for name in group}
    clocks, uses, threadings = defaultdict(set), [], []
    for binding in bindings:
        item=binding['input']; validate_input(item)
        plan['history_complete'] |= item['consumption_history_complete']
        for order in item['orders']:
            for a,b in order['before']:
                for key in (a,b):
                    node=iri(key)
                    if ({identify(n) for n in graph.objects(node,S['order_key.ordering'])}!={identify(iri(order['ordering']))}
                            or {identify(n) for n in graph.objects(node,S['order_key.source'])}!={identify(iri(order['source']))}):
                        raise ValueError('declared order keys must belong to the named ordering and source')
                plan['before'].add((str(identify(iri(a))),str(identify(iri(b)))))
        for row in item['clock']: clocks[row['native_time']].add(timestamp(row['at_time']))
        uses.extend(item['uses']); threadings.extend(item['threadings'])
        for row in item['uses']+item['threadings']:
            normalize_role_bindings(graph,row['role_bindings'])
    changed=True
    while changed:
        additions={(a,d) for a,b in plan['before'] for c,d in plan['before'] if b==c}-plan['before']
        changed=bool(additions); plan['before'].update(additions)
    if any(a==b for a,b in plan['before']): raise ValueError('declared strict write ordering contains a cycle')
    # The temporal view retains authored identities, so publish the established
    # semantic order under every known key alias after checking strictness.
    names=defaultdict(set)
    for node,canonical in identities.items():names[str(canonical)].add(str(node))
    plan['before']={(left,right) for a,b in plan['before']
                    for left in names.get(a,{a}) for right in names.get(b,{b})}
    if any(len(values)>1 for values in clocks.values()): raise ValueError('conflicting explicit clock bindings')
    for row in threadings:
        record=iri(row['record'])
        yielded=[{identities.get(p,p) for p in graph.objects(c,S['clause.pattern'])}
                 for c in graph.objects(record,M['record.postcondition_clause'])]
        allowed=set().union(*yielded) if yielded else set()
        covered=set()
        for effect in row['effects']:
            fact,pattern=iri(effect['fact']),iri(effect['pattern'])
            canonical=identities.get(pattern,pattern)
            if canonical not in allowed or not satisfies(graph,fact,pattern,row['role_bindings']):
                raise ValueError('threading effect must be an existing fact satisfying a yielded pattern')
            covered.add(canonical)
            for name in plan['aliases'].get(effect['fact'],{effect['fact']}):
                if name in plan['threaded_at'] and plan['threaded_at'][name]!=row['at']:
                    raise ValueError('one shared fact cannot have conflicting initial threading times')
                plan['threaded_at'][name]=row['at']
        if any(not patterns.intersection(covered) for patterns in yielded):
            raise ValueError('threading effects must account for every declared postcondition clause')
    return plan, clocks, uses, threadings


def qualify(graph, bindings, *, context, evaluation_time, before_events=False):
    """Evaluate explicit events at or before a native time.

    ``before_events`` reads the state immediately before events at that exact
    time without inventing a previous integer tick or an ordering within it.
    """
    plan,clocks,uses,threadings=_plan(graph,bindings)
    from .admission import instance_identity_map
    identities=instance_identity_map(graph)
    identify=lambda node:identities.get(node,node)
    fact_id=lambda name:min(plan['aliases'].get(str(name),{str(name)}))
    unresolved={}
    withheld_effects={}
    known_negative={'outside-validity-interval','superseded-write','consumed-fact','not-yet-threaded'}

    def uncertain_view(view,qs,at):
        view._precondition_completeness=getattr(graph,'_precondition_completeness',{})
        for name,events in sorted(withheld_effects.items()):
            view.remove((iri(name),S['condition.variable'],None))
            view.remove((iri(name),S['condition.satisfies'],None))
            qs.append({'fact':name,'status':'withheld','reason':'threading-preconditions-unresolved',
                'source_clauses':['4.3','3.4.2'],'native_evaluation_time':at,
                'detail':'The declared occurrence cannot establish its effect from a possibly-incomplete precondition set.',
                'threadings':events})
        for fact,events in sorted(unresolved.items()):
            for name in sorted(plan['aliases'].get(fact,{fact})):
                if name in plan['consumed']:continue
                view.remove((iri(name),S['condition.variable'],None))
                view.remove((iri(name),S['condition.satisfies'],None))
                qs.append({'fact':name,'status':'withheld','reason':'consumption-qualification-unresolved',
                    'source_clauses':['3.4.2'],'native_evaluation_time':at,
                    'detail':'An earlier declared use may have spent this fact; its event-time qualification is unresolved.',
                    'uses':sorted(events,key=lambda row:(row['at'],row['id']))})
        return view,qs

    def possible_view(view,qs):
        """Internal upper bound only; it never enters rule closure or results."""
        possible=Graph()
        for triple in view:possible.add(triple)
        possible._precondition_completeness=getattr(graph,'_precondition_completeness',{})
        definite={q['fact'] for q in qs if q['reason'] in known_negative}
        # Interval uncertainty can be reported before the consumption check;
        # it cannot revive a definitely spent premise elsewhere in the record.
        definite.update(plan['consumed'])
        for q in qs:
            if q['fact'] in definite:continue
            fact=iri(q['fact'])
            for variable in graph.objects(fact,S['condition.variable']):
                possible.add((fact,S['condition.variable'],variable))
        return possible

    def consumable(fact):
        values=set(graph.objects(iri(fact),S['condition.consumable']))
        return bool(values and values!={Literal(False)})
    def view_at(at):
        current=dict(plan)
        if at in clocks: current['clock_time']=next(iter(clocks[at]))
        # All events at one native time read the same pre-event state. This
        # includes every identity alias of a shared newly threaded fact.
        current['threaded_at']={name:at+1 if time==at else time
                                for name,time in plan['threaded_at'].items()}
        view,qs=qualify_state(graph,at,context=context,lifecycle=current)
        return uncertain_view(view,qs,at)
    outcomes=[]
    events=[(row['at'],'use',row) for row in uses]+[(row['at'],'thread',row) for row in threadings]
    # Equal-time events are evaluated against the same pre-event state. No
    # event ID or source arrival becomes a chronological tiebreak.
    for at in sorted({at for at,_,_ in events if at<evaluation_time or (at==evaluation_time and not before_events)}):
        group=[(kind,row) for t,kind,row in events if t==at]
        view,event_q=view_at(at)
        state=set(view.subjects(RDF.type,S.ConditionState))
        valid_uses=[];uncertain_uses=[]
        # Explicit uses are first checked against the shared pre-event state.
        # A matching use can select which fact a threading occurrence used.
        for kind,row in group:
            if kind!='use':continue
            fact,pattern,record=map(iri,(row['fact'],row['pattern'],row['record']))
            preconditions={identify(p) for c in graph.objects(record,M['record.precondition_clause'])
                           for p in graph.objects(c,S['clause.pattern'])}
            if identify(pattern) not in preconditions: raise ValueError('use does not name a record precondition')
            if row['fact'] in plan['consumed']:
                outcomes.append(dict(row,status='rejected-already-consumed')); continue
            if not satisfies(view,fact,pattern,row['role_bindings']) or not available(view,record,state,row['role_bindings']):
                possible=possible_view(view,event_q)
                if (satisfies(possible,fact,pattern,row['role_bindings'])
                        and available(possible,record,state,row['role_bindings'],allow_incomplete=True)):
                    dependencies=[q for q in event_q if q['reason'] not in known_negative
                        and any(satisfies(possible,iri(q['fact']),p,row['role_bindings']) for p in preconditions)]
                    from .scopes import incomplete_preconditions
                    for marker in incomplete_preconditions(graph,record):
                        dependencies.extend(marker['qualifications'])
                    outcome=dict(row,status='qualification-unresolved',qualifications=dependencies)
                    outcomes.append(outcome)
                    if consumable(fact):uncertain_uses.append(outcome)
                    continue
                outcomes.append(dict(row,status='not-qualifying')); continue
            outcome=dict(row,status='qualifying');outcomes.append(outcome);valid_uses.append(outcome)
        absorbed=set();pending=[]
        for kind,row in group:
            if kind!='thread':continue
            record=iri(row['record'])
            if not available(view,record,state,row['role_bindings']):
                from .scopes import incomplete_preconditions
                markers=incomplete_preconditions(graph,record)
                if markers and available(view,record,state,row['role_bindings'],allow_incomplete=True):
                    outcome=dict(row,status='qualification-unresolved',
                        qualifications=[q for marker in markers for q in marker['qualifications']])
                    outcomes.append(outcome)
                    # A possible occurrence can have spent a matched consumable
                    # premise even when no separate use row was supplied. Keep
                    # each possible selection uncertain; do not mark it spent or
                    # let an independently complete later request reuse it.
                    for clause in sorted(graph.objects(record,M['record.precondition_clause']),key=str):
                        for pattern in sorted(graph.objects(clause,S['clause.pattern']),key=str):
                            for fact in sorted(state,key=str):
                                if consumable(fact) and satisfies(view,fact,pattern,row['role_bindings']):
                                    uncertain_uses.append(dict(outcome,fact=str(fact),
                                        pattern=str(pattern),threading=row['id']))
                    for effect in row['effects']:
                        for name in plan['aliases'].get(effect['fact'],{effect['fact']}):
                            withheld_effects.setdefault(name,[]).append(outcome)
                    continue
                raise ValueError('threading record is not applicable in its declared pre-event state')
            selected={};explicit=[]
            for clause in graph.objects(record,M['record.precondition_clause']):
                patterns={identify(p) for p in graph.objects(clause,S['clause.pattern'])}
                pattern=next(iter(patterns))  # available() established one semantic pattern
                candidates={fact_id(f):f for f in state if satisfies(view,f,pattern,row['role_bindings'])}
                if not any(consumable(f) for f in candidates):continue
                matches=[u for u in valid_uses if identify(iri(u['record']))==identify(record)
                    and identify(iri(u['pattern']))==pattern and fact_id(u['fact']) in candidates
                    and normalize_role_bindings(graph,u['role_bindings'])==normalize_role_bindings(graph,row['role_bindings'])]
                if len(matches)>1 or (len(candidates)>1 and len(matches)!=1):
                    raise ValueError('ambiguous consumable precondition requires one explicit same-time use selection')
                chosen=fact_id(matches[0]['fact']) if matches else next(iter(candidates))
                if matches:
                    use=matches[0]
                    if use['id'] in absorbed and use.get('threading')!=row['id']:
                        raise ValueError('explicit use selection is ambiguous between simultaneous threadings')
                    use['threading']=row['id'];absorbed.add(use['id']);explicit.append(use['id'])
                if consumable(chosen):
                    selected.setdefault(chosen,set()).update(u['id'] for u in matches)
            for fact,ids in selected.items():
                pending.append((fact,('thread',row['id']),ids or {row['id']}))
            outcomes.append(dict(row,status='threaded',shared_fact_ids=[e['fact'] for e in row['effects']],
                                 consumed_facts=sorted(selected),selected_uses=sorted(set(explicit))))
        for use in valid_uses:
            if use['id'] not in absorbed and consumable(use['fact']):
                pending.append((fact_id(use['fact']),('use',use['id']),{use['id']}))
        spent=defaultdict(dict)
        for fact,occurrence,ids in pending:spent[fact].setdefault(occurrence,set()).update(ids)
        for fact,occurrences in spent.items():
            ids=sorted({use for uses in occurrences.values() for use in uses})
            if len(occurrences)>1:
                if any(kind=='thread' for kind,_ in occurrences):
                    raise ValueError('simultaneous threading consumption is unresolved; no occurrence order is established')
                for outcome in outcomes:
                    if outcome.get('id') in ids and outcome.get('at')==at:
                        outcome['status']='simultaneous-consumption-unresolved'
                        outcome['qualification']={
                            'source_clauses':['3.4.2','6.3.1'],
                            'detail':'No declared event order identifies the first use of this shared consumable fact.'}
            for name in plan['aliases'].get(fact,{fact}):
                plan['consumed'][name]={'at':at,'uses':ids,
                    'occurrences':sorted(identifier for _,identifier in occurrences),'first_use_unique':len(occurrences)==1}
        for use in uncertain_uses:
            unresolved.setdefault(fact_id(use['fact']),[]).append(use)
    if evaluation_time in clocks: plan['clock_time']=next(iter(clocks[evaluation_time]))
    if before_events:
        plan['threaded_at']={name:evaluation_time+1 if time==evaluation_time else time
                             for name,time in plan['threaded_at'].items()}
    view,qs=qualify_state(graph,evaluation_time,context=context,lifecycle=plan)
    view,qs=uncertain_view(view,qs,evaluation_time)
    results=[envelope(binding,context,evaluation_time,uses=[r for r in outcomes if 'fact' in r],
                threadings=[r for r in outcomes if 'effects' in r],
                active_facts=sorted(str(f) for f in view.subjects(RDF.type,S.ConditionState)
                                    if list(view.objects(f,S['condition.variable']))),
                phase='before-events' if before_events else 'after-events',
                consumed=plan['consumed'],qualifications=qs,source_clauses=['3.4','3.4.1','3.4.1.1','3.4.2','6.3'],
                frame_silence='Frame conditions and parallel-chain interference remain unspecified (§6.3).')
             for binding in bindings]
    return view,qs,results
