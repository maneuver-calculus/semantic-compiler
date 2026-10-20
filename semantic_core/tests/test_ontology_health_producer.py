"""Ordinary carrier observations produce §8.2 table health, not authored verdicts."""
import importlib
import unittest

from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD, OWL

D = Namespace('https://maneuvercalculus.org/ontology/detection/')
C = Namespace('https://maneuvercalculus.org/ontology/context/')
P = Namespace('https://maneuvercalculus.org/ontology/provenance/')
EX = Namespace('urn:health:test:')
TIME = '2026-10-12T12:00:00Z'


class HealthProducerTests(unittest.TestCase):
    def module(self):
        try:
            return importlib.import_module('mc_ontology.health')
        except ModuleNotFoundError:
            self.fail('The ordinary-input health producer is missing')

    def graph(self, combinator='k_of_n', threshold=2, enrichment=True):
        g = Graph()
        g.add((EX.face, RDF.type, D.Face))
        g.add((EX.face, D['face.combinator'], D['combinator.' + combinator]))
        if threshold is not None:
            g.add((EX.face, D['face.combinator_threshold'], Literal(threshold)))
        for source in (EX.a, EX.b, EX.c):
            g.add((EX.face, D['face.trigger_source'], source))
            g.add((source, RDF.type, D.Source))
        if enrichment:
            g.add((EX.face, D['face.enrichment_source'], EX.enrich))
            g.add((EX.enrich, RDF.type, D.Source))
        return g

    def item(self, ups=('a', 'b', 'c'), enrichment='up'):
        statuses = [{'source': str(EX[s]), 'availability': 'up' if s in ups else 'down',
                     'trust': 'trusted'} for s in ('a', 'b', 'c')]
        if enrichment is not None:
            statuses.append({'source': str(EX.enrich), 'availability': enrichment, 'trust': 'trusted'})
        return {'kind': 'health_evaluation', 'id': str(EX.request), 'faces': [str(EX.face)],
                'at_time': TIME, 'source_statuses': statuses}

    def produce(self, item, graph=None):
        return self.module().produce(graph if graph is not None else self.graph(),
            [{'input': item, 'source_event': 'event-1'}], context='urn:health:context', evaluation_time=12)

    def result(self, item, graph=None):
        return self.produce(item, graph)['results'][0]['faces'][0]

    def test_all_four_normative_rows_and_enrichment_priority(self):
        cases = [(('a',), 'up', 'blind'), (('a', 'b'), 'down', 'degraded'),
                 (('a', 'b'), 'up', 'uncertain'), (('a', 'b', 'c'), 'up', 'live')]
        for up, enrichment, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(expected, self.result(self.item(up, enrichment))['health'])

    def test_missing_trigger_or_enrichment_is_escalated_not_not_down(self):
        for target in ('a', 'enrich'):
            with self.subTest(target=target):
                item = self.item()
                item['source_statuses'] = [s for s in item['source_statuses'] if s['source'] != str(EX[target])]
                result = self.result(item)
                self.assertIsNone(result['health'])
                self.assertTrue(result['escalation_required'])

    def test_known_failed_trigger_forces_blind_despite_other_unreported_sources(self):
        item=self.item(('a',),enrichment=None)
        item['source_statuses']=[s for s in item['source_statuses'] if s['source']!=str(EX.a)]
        result=self.result(item,self.graph('required',None))
        self.assertEqual('blind',result['health'])
        self.assertEqual(1,result['maximum_possible_up_trigger_count'])
        self.assertTrue(result['qualifications'])

    def test_source_alias_does_not_create_extra_trigger_margin(self):
        g=self.graph('redundant',None,False)
        g.add((EX.a,OWL.sameAs,EX.a_alias))
        g.add((EX.face,D['face.trigger_source'],EX.a_alias))
        item=self.item(('a',),enrichment=None)
        item['source_statuses'].append({'source':str(EX.a_alias),'availability':'up','trust':'trusted'})
        result=self.result(item,g)
        self.assertEqual('uncertain',result['health'])
        self.assertEqual(3,result['trigger_count'])
        self.assertEqual(1,result['up_trigger_count'])

    def test_control_effect_on_source_alias_reaches_the_shared_source(self):
        g=self.graph('required',None)
        g.add((EX.a,OWL.sameAs,EX.a_alias))
        item=self.item();item['killed_controls']=[str(EX.control)]
        item['control_effects']=[{'control':str(EX.control),'source':str(EX.a_alias),
            'attribution':{'kind':'defensive-change','actor':str(EX.control)}}]
        self.assertEqual('blind',self.result(item,g)['health'])

    def test_undeclared_and_out_of_range_threshold_never_default(self):
        for value in (None, 0, 4):
            with self.subTest(value=value):
                self.assertIsNone(self.result(self.item(), self.graph(threshold=value))['health'])

    def test_required_and_redundant_have_source_defined_thresholds(self):
        # §8.2 table has no required-combinator exemption: n-of-n has no margin.
        self.assertEqual('uncertain', self.result(self.item(), self.graph('required', None))['health'])
        self.assertEqual('blind', self.result(self.item(('a', 'b')), self.graph('required', None))['health'])
        self.assertEqual('uncertain', self.result(self.item(('a',)), self.graph('redundant', None))['health'])
        self.assertEqual('live', self.result(self.item(('a', 'b')), self.graph('redundant', None))['health'])

    def test_trigger_plus_enrichment_uses_explicit_threshold_only(self):
        self.assertIsNone(self.result(self.item(), self.graph('trigger_plus_enrichment', None))['health'])
        self.assertEqual('degraded', self.result(self.item(('a', 'b'), 'down'),
                         self.graph('trigger_plus_enrichment', 2))['health'])

    def test_untrusted_up_source_is_available_but_qualification_travels(self):
        item = self.item()
        item['source_statuses'][0]['trust'] = 'untrusted'
        result = self.result(item)
        self.assertEqual('live', result['health'])
        self.assertIn('untrusted-trigger-used', [q['code'] for q in result['qualifications']])
        self.assertFalse(result['absence_evidence_eligible'])

    def test_failed_validation_is_blind_despite_live_telemetry(self):
        g = self.graph()
        g.add((EX.face, D['face.validation_status'], D['validation.status.failed']))
        result = self.result(self.item(), g)
        self.assertEqual('live', result['telemetry_health'])
        self.assertEqual('blind', result['health'])

    def test_future_validation_cannot_justify_absence_at_an_earlier_time(self):
        g=self.graph();g.add((EX.face,D['face.validation_status'],D['validation.status.validated']))
        g.add((EX.face,D['face.validation_test'],Literal('future-validation')))
        g.add((EX.face,D['face.validation_date'],Literal('2026-10-13',datatype=XSD.date)))
        result=self.result(self.item(),g)
        self.assertEqual('live',result['health'])
        self.assertFalse(result['absence_evidence_eligible'])
        self.assertIn('validation-not-established-at-time',{q['code'] for q in result['qualifications']})

    def test_shared_resource_failure_affects_all_declared_sources_and_carries_actor(self):
        g = self.graph('redundant', None, False)
        for source in (EX.a, EX.b, EX.c):
            g.add((source, D['source.shares_collection_via'], EX.agent))
        item = self.item(enrichment=None)
        item['resource_statuses'] = [{'resource': str(EX.agent), 'availability': 'down',
            'attribution': {'kind': 'defensive-change', 'actor': str(EX.upgrade)}}]
        result = self.result(item, g)
        self.assertEqual('blind', result['health'])
        self.assertTrue(all(s['availability'] == 'down' for s in result['sources']))
        self.assertIn(str(EX.upgrade), str(result['sources']))

    def test_dependency_cycle_rejected(self):
        item = self.item()
        item['face_dependencies'] = [{'face': str(EX.face), 'requires_faces': [str(EX.other)]},
                                     {'face': str(EX.other), 'requires_faces': [str(EX.face)]}]
        with self.assertRaisesRegex(ValueError, 'cycl'):
            self.produce(item)

    def test_explicit_time_provenance_and_source_event_are_carried(self):
        output = self.produce(self.item())
        result = output['results'][0]
        self.assertEqual(TIME, result['at_time'])
        self.assertEqual(['event-1'], result['source_events'])
        hf = URIRef(result['faces'][0]['health_fact'])
        self.assertIn((hf, RDF.type, D.HealthFact), output['derived'])
        self.assertIn((hf, P.kind, P['kind.derived']), output['derived'])
        ec = next(output['derived'].objects(hf, C.at_evaluation_context))
        self.assertIn((ec, C['evaluation.time'], Literal(TIME, datatype=XSD.dateTime)), output['derived'])

    def test_conflicting_source_observations_do_not_select_arbitrary_winner(self):
        item = self.item()
        item['source_statuses'].append({'source': str(EX.a), 'availability': 'down', 'trust': 'trusted'})
        self.assertIsNone(self.result(item)['health'])

    def test_conflicting_trust_does_not_erase_known_source_availability(self):
        item=self.item()
        item['source_statuses'].append({'source':str(EX.a),'availability':'up','trust':'untrusted'})
        result=self.result(item)
        self.assertEqual('live',result['health'])
        source=next(s for s in result['sources'] if s['source']==str(EX.a))
        self.assertEqual('up',source['availability'])
        self.assertEqual('unknown',source['trust'])
        self.assertFalse(result['absence_evidence_eligible'])
        self.assertIn('trigger-trust-unreported',{q['code'] for q in result['qualifications']})

    def test_unknown_input_fields_and_relative_ids_are_rejected(self):
        for change in ({'id': 'relative'}, {'health': 'live'}):
            item = self.item(); item.update(change)
            with self.assertRaises(ValueError):
                self.module().validate_input(item)


if __name__ == '__main__':
    unittest.main()
