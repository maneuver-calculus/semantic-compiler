import json
from pathlib import Path
from mc_mvp.engine import RANKS
root=Path('semantic_core/schemas')
ref=lambda name:{'$ref':'#/$defs/'+name}
obj=lambda props,required:{'type':'object','properties':props,'required':required}
string={'type':'string','minLength':1}
valid={'type':'array','prefixItems':[{'type':'integer'},{'type':['integer','null']}],'minItems':2,'maxItems':2}
q=obj({k:{'enum':v} for k,v in RANKS.items()},list(RANKS))
a=obj({'id':string,'subject':string,'predicate':string,'value':{},'valid_time':valid,
       'order':obj({'domain':string,'key':{'type':'integer'}},['domain','key']),
       'provenance':{'enum':['asserted','measured']},'qualifiers':q,'function':string,'test':ref('test')},
       ['id','subject','predicate','value','valid_time','order','provenance','qualifiers'])
a['allOf']=[{'if':{'properties':{'provenance':{'const':'measured'}}},'then':{'required':['test']}}]
test=obj({k:{} for k in ['id','date','varied','observed','criterion','population','source_type']},['id','date','varied','observed','criterion','population','source_type'])
record=obj({'id':string,'source':string,'source_type':string,'custody':{'type':'array','items':string},'raw_artifact':string,
            'parser':obj({'id':string,'version':string},['id','version']),'assertions':{'type':'array','items':ref('atomicAssertion')}},
           ['id','source','custody','raw_artifact','parser','assertions'])
proposal=obj({k:string for k in ['id','source_record','model','model_version','prompt','extraction_contract']},['id','source_record','model','model_version','prompt','extraction_contract','assertions'])
proposal['properties']['assertions']={'type':'array','items':ref('atomicAssertion')}
rule=obj({'id':string,'version':string,'op':{'enum':['query','all','any','copy','report','policy','compare','absence','diagnostic']},
          'inputs':{'type':'array','items':string},'annotations':{'type':'array','items':string}},['id','version','op'])
context=obj({'versions':obj({k:string for k in ['contract','spec','ontology','library','core','mapping','visibility','policy']},
                            ['contract','spec','ontology','library','core','mapping','visibility','policy']),
             'rules':{'type':'array','items':ref('rule')},'order_domains':{'type':'array','items':string},
             'reference_points':{'type':'object','additionalProperties':string},'completeness':{'type':'object'}},
            ['versions','rules','order_domains','reference_points','completeness'])
event=obj({'seq':{'type':'integer','minimum':1},'record_time':{'type':'integer'},'kind':{'enum':['context','record','proposal']},
           'payload':{'type':'object'},'previous':string,'id':string},['seq','record_time','kind','payload','previous','id'])
event['allOf']=[{'if':{'properties':{'kind':{'const':k}}},'then':{'properties':{'payload':ref(k)}}} for k in ['context','record','proposal']]
schema={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:mc-mvp:input:1',
        'title':'MC MVP canonical history and source schema; extensions declared under frozen 0.2.0',
        '$defs':{'atomicAssertion':a,'test':test,'record':record,'proposal':proposal,'rule':rule,'context':context,'event':event},
        **obj({'format':{'const':'mc-history/1'},'events':{'type':'array','items':ref('event')}},['format','events'])}
(root/'history.schema.json').write_text(json.dumps(schema,indent=2),encoding='utf-8')
env=obj({'assertions':{'type':'array','items':string,'uniqueItems':True},'valid_time':valid,'dimensions':q,
         'provenance':{'type':'array','items':string}},['assertions','valid_time','dimensions','provenance'])
row=obj({'id':string,'scope':string,'value':{},'provenance':{'enum':['derived','measured']},'dimensions':q,
         'established':{'type':'boolean'},'support_environments':{'type':'array','items':env},
         'valid_intervals':{'type':'array','items':valid},'receipt':{'type':'object'},'annotations':{'type':'object'},'test_receipts':{'type':'array'}},
        ['id','scope','value','provenance','dimensions','established','support_environments','valid_intervals','receipt','annotations','test_receipts'])
world={'$schema':schema['$schema'],'$id':'urn:mc-mvp:world-ir:1',**obj({'schema_version':{'const':'mc-world-ir/1.0.0'},
       'history_prefix':{'type':'integer'},'history_head':string,'context_id':string,'evaluation_time':{'type':'integer'},
       'versions':context['properties']['versions'],'completeness':{'type':'object'},'assessments':{'type':'object','additionalProperties':row},
       'dependencies':{'type':'object'},'typed_visibility':{'type':'array'},'semantic_digest':string},
       ['schema_version','history_prefix','history_head','context_id','evaluation_time','versions','completeness','assessments','dependencies','typed_visibility','semantic_digest'])}
(root/'world-ir.schema.json').write_text(json.dumps(world,indent=2),encoding='utf-8')
(root/'extension-signatures.json').write_text(json.dumps({'status':'FROZEN_CONTRACT_EXTENSION_NOT_CANONICAL_MC_CORE',
 'contract':'admission-clauses/0.2.0','namespace':'urn:mc-mvp:extension:',
 'relations':{'supplied':{'domain':'Source','range':'RecordEnvelope'},'canAccess':{'domain':'ReferencePoint','range':'SensorControlFunctionInstance'},
              'exposes':{'domain':'SensorControlFunctionInstance','range':'Attribute'},'couldObserve':{'domain':'ReferencePoint','range':'AtomicAssertion'},
              'observedBy':{'domain':'AtomicAssertionOrRecord','range':'ReferencePoint'}},
 'encoding':'canAccess:functionID and observedBy:recordID are typed predicate encodings; observedBy is stored inverse for indexed lookup',
 'composition_rule_home':'mc_rules_visibility/1.0.0; never appended to canonical ontology rule shelf',
 'sensor_function_fields':['functions','entity_types','attributes_exposed','configuration_required_per_attribute','configuration','pmq_elements',
                           'transition_capability','runtime_state','governing_policy','reliability','altitude','entity','posture_evidence'],
 'support_and_validity':'carried by enclosing immutable atomic assertion and resulting support environments'},indent=2),encoding='utf-8')
print('wrote history, World IR and extension signature schemas')
