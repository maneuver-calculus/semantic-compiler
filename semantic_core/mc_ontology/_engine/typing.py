"""Library-relative precondition readings and target-relative attribution (§4.6).

Attributes/dispositions are derived per explicit finite scope. Scope-dependent
booleans are never collapsed into inconsistent unqualified clause properties.
An unsatisfied ambient clause excludes its maneuver before attribution; the
exclusion travels with the target's completeness result.
"""
from collections import defaultdict
from rdflib import Graph, Literal, Namespace, RDF, XSD
from .analysis_requests import _scope
from .producer_support import fields,iri,iris,envelope,qualification,timestamp
from .required_sets import reachable
from .temporal import S
from .lifecycle import satisfies, normalize_role_bindings
M=Namespace('https://maneuvercalculus.org/ontology/maneuver/')


def validate_input(item):
    fields(item,{'kind','id','library_scope','target_scope','state_facts','coverage_evaluations'}, {'attempts','role_bindings','at_time','library_revision'})
    if item['kind']!='typing_evaluation': raise ValueError('invalid typing carrier')
    for name in ('id','library_scope','target_scope'): iri(item[name])
    for name in ('state_facts','coverage_evaluations'): iris(item[name],name)
    if 'library_revision' in item and (not isinstance(item['library_revision'],str) or not item['library_revision'].strip()):
        raise ValueError('typing library_revision must be an explicit nonempty library revision')
    if 'at_time' in item:timestamp(item['at_time'])
    roles=item.get('role_bindings',{})
    if not isinstance(roles,dict):raise ValueError('role_bindings must map roles to entities')
    for role,entity in roles.items():iri(role);iri(entity)
    for attempt in item.get('attempts',[]):
        fields(attempt,{'clause','status','evidence'})
        iri(attempt['clause']);iris(attempt['evidence'],'attempt evidence',True)
        if attempt['status'] not in ('not-attempted','attempted-not-established','attempted-established'):
            raise ValueError('attempt trace must distinguish an explicit outcome')


def _reachable_values(graph,pattern,identify=lambda node:node):
    variables={identify(n) for n in graph.objects(pattern,S['pattern.variable'])}
    if len(variables)!=1:return None,None,[]
    variable=next(iter(variables))
    admitted={identify(n) for n in graph.objects(variable,S['variable.admits_value'])}
    declared={identify(n) for n in graph.objects(variable,S['variable.reachable_value'])}
    if not admitted:return None,None,[qualification('value-domain-unreported','3.1.2','Reachability requires a declared value domain.')]
    values=admitted&declared if declared else admitted
    q=[] if declared else [qualification('default-open-reachable-range','3.1.2','No explicit range was declared; this attribution relies on all admitted values being reachable.')]
    required={identify(n) for n in graph.objects(pattern,S['pattern.required_value'])}
    operators=set(graph.objects(pattern,S['pattern.operator']))
    if len(operators)!=1:return None,None,q
    operator=next(iter(operators))
    relation={S['operator.dominates']:S['order.dominates'],S['operator.subsumes']:S['order.subsumes']}.get(operator)
    if operator not in (S['operator.equals'],S['operator.dominates'],S['operator.subsumes']):return None,None,q
    matches=lambda v:bool({identify(n) for n in (reachable(graph,v,relation) if relation else {v})}&required)
    return any(matches(v) for v in values),any(not matches(v) for v in values),q


def produce(graph,bindings,*,context,evaluation_time,prior_results=(),state_qualifications=()):
    from .admission import instance_identity_map
    identities=instance_identity_map(graph)
    identify=lambda node:identities.get(node,node)
    fact_names={str(node):str(canonical) for node,canonical in identities.items()}
    results,all_q,attributes=[],[],defaultdict(set)
    for binding in bindings:
        item=binding['input'];validate_input(item)
        proof=Graph();library=_scope(graph,iri(item['library_scope']),proof,allow_empty=True)
        target=_scope(graph,iri(item['target_scope']),proof)
        clauses,exclusions,q=[],defaultdict(set),[]
        revision=item.get('library_revision')
        if revision is None:
            q.append(qualification('typing-library-revision-unreported','2.5',
                'Clause typing is relative to the declared library scope, whose maneuver-library revision is unreported. '
                'The execution profile is not its revision; cross-revision comparability or invariance is not established.',
                input_id=item['id'],library_scope=item['library_scope']))
        clocks={timestamp(clock['at_time']) for result in prior_results
                if result.get('kind')=='state_lifecycle'
                for clock in result.get('input',{}).get('clock',[])
                if clock['native_time']==evaluation_time}
        at=timestamp(item['at_time']) if 'at_time' in item else (next(iter(clocks)) if len(clocks)==1 else None)
        if at is not None and clocks and clocks!={at}:
            q.append(qualification('attribution-clock-conflict','3.4.2;10.2',
                'The attribution date differs from the declared clock for this native evaluation time.'))
            at=None
        selected_coverage=[r for r in prior_results if r.get('kind')=='coverage_evaluation'
            and r.get('input_id') in item['coverage_evaluations']]
        if selected_coverage and at is None:
            q.append(qualification('attribution-time-unreported','3.4.2;10.2',
                'Dated defensive coverage needs an explicit matching attribution time or native clock binding.'))
        timed_coverage=[r for r in selected_coverage if at is not None and r.get('at_time') is not None
                        and timestamp(r['at_time'])==at and r.get('evaluation_time')==evaluation_time]
        if at is not None and len(timed_coverage)!=len(selected_coverage):
            q.append(qualification('attribution-coverage-time-mismatch','3.4.2;10.2',
                'Coverage at another stated or native evaluation time cannot establish held prevention.'))
        if len({r.get('posture') for r in timed_coverage})>1:
            q.append(qualification('attribution-posture-ambiguous','4.6.4;10.2',
                'Selected coverage spans different deployment postures; no single current placement is established.'))
            timed_coverage=[]
        state_q=list(state_qualifications)
        if at is not None:
            from .temporal import qualify_state
            interval_reasons={'validity-interval-unresolved','evaluation-context-unresolved',
                              'outside-validity-interval','interval-endpoint-policy-unresolved'}
            _,at_q=qualify_state(graph,evaluation_time,context=context,
                                lifecycle={'clock_time':at,'history_complete':True})
            state_q=[x for x in state_q if x.get('reason') not in interval_reasons]
            state_q.extend(x for x in at_q if x.get('reason') in interval_reasons)
        # Preserve historical qualifications, but let definite current-state
        # exclusion win for that fact (including its aliases). Its unresolved
        # earlier use cannot dispute an independently established successor.
        reasons_by_fact=defaultdict(set)
        for row in state_q:
            if row.get('fact') is not None:
                reasons_by_fact[fact_names.get(row['fact'],row['fact'])].add(row.get('reason'))
        excluded_state={fact for fact,reasons in reasons_by_fact.items() if reasons.intersection(
            {'superseded-write','outside-validity-interval','consumed-fact','not-yet-threaded'})}
        library={identify(n) for n in library};target={identify(n) for n in target}
        from .scopes import incomplete_preconditions
        incomplete = [marker for record in sorted(target, key=str)
                      for marker in incomplete_preconditions(graph, record, prior_results=prior_results)]
        q.extend(item_q for marker in incomplete for item_q in marker['qualifications'])
        patterns={p for record in library for clause in graph.objects(record,M['record.postcondition_clause'])
                  for p in graph.objects(clause,S['clause.pattern'])}
        for record in sorted(target,key=str):
            if (record,RDF.type,M.Record) not in graph:raise ValueError('target member must be a maneuver record')
            local=[]
            for clause in sorted({identify(n) for n in graph.objects(record,M['record.precondition_clause'])},key=str):
                ps=list({identify(n) for n in graph.objects(clause,S['clause.pattern'])})
                if len(ps)!=1:raise ValueError('precondition clause requires one pattern')
                pattern=ps[0];vs={identify(n) for n in graph.objects(pattern,S['pattern.variable'])}
                origins={o for v in vs for o in graph.objects(v,S['variable.origin'])}
                defender=(S['origin.defender'] in origins) if len(origins)==1 else None
                adversary=any((p,S['pattern.establishes'],pattern) in graph for p in patterns)
                reading=None if defender is None else { (True,False):'composable',(False,True):'hardening-absence',
                    (True,True):'contested',(False,False):'ambient'}[(adversary,defender)]
                roles={identify(r) for r in graph.objects(pattern,S['pattern.role'])}
                bound=normalize_role_bindings(graph,item.get('role_bindings',{}))
                entities={iri(bound[str(r)]) for r in roles if str(r) in bound}
                state_nodes={identify(iri(f)) for f in item['state_facts']}
                relevant_state={f for f in state_nodes if vs.intersection(graph.objects(f,S['condition.variable']))
                    and (not roles or entities.intersection(graph.objects(f,S['condition.entity'])))}
                disputed=any(str(f) in reasons_by_fact and str(f) not in excluded_state for f in relevant_state)
                unavailable=set(reasons_by_fact)
                usable={f for f in relevant_state if str(f) not in unavailable}
                known_state=bool(usable) and all(str(r) in bound for r in roles) and not disputed
                satisfied=any(satisfies(graph,f,pattern,bound) for f in usable) if known_state else None
                satisfying,defeating,rq=_reachable_values(graph,pattern,identify) if defender else (None,None,[])
                q.extend(rq)
                relevant=[r for r in timed_coverage if identify(iri(r['maneuver']))==record]
                held=any(d['deployed'] and any(p['function']=='prevent' and p['locus']=='precondition'
                        and identify(iri(p['component'])) in (pattern,clause) and p['structurally_breaks'] for p in d['placements'])
                    for r in relevant for d in r.get('defenses',[]))
                trace=[a for a in item.get('attempts',[]) if a['clause']==str(clause)]
                disposition=None
                if not satisfied:
                    if satisfied is None or reading is None:disposition='undetermined'
                    elif reading=='composable':disposition='precondition-unmet'
                    elif reading=='ambient':exclusions[str(record)].add('unsatisfied ambient clause')
                    elif reading=='hardening-absence':
                        if satisfying is False or defeating is False:
                            disposition='unreachable-by-defender'
                            exclusions[str(record)].add('unsatisfied hardening clause unreachable by defender; read as ambient for attribution')
                        elif satisfying is True and defeating is True and held:disposition='defended'
                        else:disposition='undetermined'
                    else:
                        if len(trace)==1 and trace[0]['status']=='not-attempted':disposition='precondition-unmet'
                        elif len(trace)==1 and trace[0]['status']=='attempted-not-established' and held and satisfying is True and defeating is True:disposition='defended'
                        else:disposition='undetermined'
                if disposition=='undetermined':q.append(qualification('clause-attribution-undetermined','4.6.4;4.6.6','Missing typing, current state, defensive placement or distinguishing trace prevents a defended conclusion.',clause_id=str(clause)))
                row={'record':str(record),'clause':str(clause),'pattern':str(pattern),'adversary_establishable':adversary,
                     'defender_settable':defender,'reading':reading,'satisfied':satisfied,
                     'satisfying_value_reachable':satisfying,'defeating_value_reachable':defeating,
                     'held_prevention':held,'attempt_trace':trace,'disposition':disposition,'qualifications':rq}
                local.append(row)
            if str(record) in exclusions:
                for row in local:
                    # Retain the source-mandated reachability diagnosis while
                    # excluding this maneuver from defensive attribution.
                    if row['disposition']!='unreachable-by-defender':row['disposition']=None
                    row['attribution']='excluded-before-attribution'
            clauses.extend(local)
        for row in clauses:
            for name in ('adversary_establishable','defender_settable'):
                if row[name] is not None:attributes[(iri(row['clause']),S['clause.'+name])].add(row[name])
        result=envelope(binding,context,evaluation_time,library_scope=item['library_scope'],library_revision=revision,target_scope=item['target_scope'],
                at_time=at.isoformat() if at is not None else None,state_qualifications=state_q,
                library_members=sorted(map(str,library)),clauses=clauses,excluded_records=sorted(set(exclusions)),
                completeness={'scope':item['target_scope'],'declared_members':sorted(map(str,target)),
                              'possibly_incomplete_preconditions':incomplete,
                              'exclusions':[{'record':r,'reason':reason,
                                  'source_clause':'4.6.4;4.6.5' if 'unreachable' in reason else '4.6.5'}
                                  for r in sorted(exclusions) for reason in sorted(exclusions[r])]},
                qualifications=q,source_clauses=['2.5','3.1.1','3.1.2','4.6.1','4.6.2','4.6.3','4.6.4','4.6.5','4.6.6'])
        results.append(result);all_q.extend(q)
    derived=Graph()
    for (subject,predicate),values in attributes.items():
        if len(values)==1:derived.add((subject,predicate,Literal(next(iter(values)),datatype=XSD.boolean)))
        else:all_q.append(qualification('clause-attribute-scope-dependent','4.6.1','Different explicitly scoped libraries give different attributes; only scoped computation results carry these values.',clause_id=str(subject)))
    return {'derived':derived,'results':results,'qualifications':all_q,'source_clauses':['2.5','4.6.1','4.6.2','4.6.3','4.6.4','4.6.5','4.6.6']}
