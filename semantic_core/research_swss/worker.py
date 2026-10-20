"""Durable generation with atomic reservations in the sole WorldSession authority."""
from copy import deepcopy
from time import time, monotonic
from uuid import uuid4
from mc_mvp.history import canonical, digest
from .contracts import record
from .integration import integrate
from .policy import BudgetExceeded

LEDGER = 'research-swss-budget/1'
ACTIVE = {'reserved', 'dispatching'}


class _DispatchStopped(Exception):
    def __init__(self, status):
        self.status = status


class ResearchWorker:
    def __init__(self, store, authorization, provider):
        self.store, self.authorization, self.provider = store, authorization, provider

    def _save(self, operation_id, state, data, refs):
        for _ in range(8):
            head = self.store.head
            try:
                old = self.store.get('job:' + operation_id, principal=self.authorization.principal)
            except KeyError:
                old = None
            if (old and not data.get('budget_attempt_id') and
                    (old['data'].get('budget_attempt_id') or self._usage_known(old['data']))):
                # A losing/unowned run must not replace the dispatcher's job,
                # even when it observes pending or a just-persisted result.
                return {'status': 'accepted', 'retained_existing_job': True}
            job = record('job', 'job:' + operation_id, dict(data, operation_id=operation_id, state=state),
                         parents=[old['revision']] if old else [], refs=refs,
                         access=[self.authorization.principal], actor=self.authorization.principal)
            receipt = self.store.commit(operation_id + ':job:' + job['revision'], [job],
                                        expected_head=head, actor=self.authorization.principal)
            if receipt['status'] != 'conflict':
                return receipt
        return {'status': 'conflict'}

    def _accounting_records(self):
        # Internal cost accounting survives revocation. No source IDs/text are
        # stored in this ledger or passed from it to the model/browser.
        auth = self.authorization
        return [r for r in self.store.all_records() if r['type'] == 'job'
                and r['actor'] == auth.principal]

    @staticmethod
    def _usage_known(data):
        usage = data.get('usage', {})
        return (type(usage.get('total_tokens')) is int and usage['total_tokens'] >= 0
                and usage.get('telemetry_available') is not False)

    def _reserve(self, operation_id, request_digest):
        auth = self.authorization
        identifier = 'budget:' + auth.authorization_id + ':' + operation_id
        for _ in range(8):
            # Read head before accounting: native expected-head CAS makes the
            # check and reservation atomic against every other reservation.
            head = self.store.head
            principal_records = self._accounting_records()
            # Operation identity is global to this principal, even when the
            # authorization grant is refreshed. Include reservations before
            # their ordinary job exists, under this same native-head CAS.
            operation_attempts = {r['data']['attempt_id']: r for r in principal_records
                                  if r['data'].get('ledger') == LEDGER
                                  and r['data'].get('operation_id') == operation_id}
            if any(r['data']['request_digest'] != request_digest for r in operation_attempts.values()):
                raise ValueError('operation ID reused with a different run request')
            if any(r['data']['state'] == 'accepted' for r in operation_attempts.values()):
                return 'completed', None
            if any(r['data']['state'] in ACTIVE for r in operation_attempts.values()):
                return 'pending', None
            accounting = [r for r in principal_records
                          if r['data'].get('authorization_id') == auth.authorization_id]
            rows = [r for r in accounting if r['data'].get('ledger') == LEDGER]
            attempts = {r['data']['attempt_id']: r for r in rows}
            latest = {r['id']: r for r in rows}
            old = latest.get(identifier)
            if old and old['data']['request_digest'] != request_digest:
                raise ValueError('operation ID reused with a different run request')
            if old and old['data']['state'] == 'accepted':
                # A losing CAS can retry after the winner fully completes.
                # Integration may already have passed its saved-artifact check;
                # never turn that stale read into another dispatch reservation.
                return 'completed', None
            calls = sum(r['data'].get('provider_called', False) for r in attempts.values())
            tokens = sum(r['data']['usage']['total_tokens'] for r in attempts.values()
                         if self._usage_known(r['data']))
            # Preserve legacy paid work during adapter upgrades. New ordinary
            # job checkpoints carry budget_accounting and are not counted twice.
            legacy = [r for r in accounting if r['data'].get('ledger') != LEDGER
                      and r['data'].get('budget_accounting') != LEDGER]
            legacy_latest = {r['id']: r for r in legacy}
            legacy_dispatch = {}
            for r in legacy:
                if r['data']['state'] == 'dispatching':
                    legacy_dispatch[r['id']] = legacy_dispatch.get(r['id'], 0) + 1
            legacy_called = {identifier: max(legacy_dispatch.get(identifier, 0),
                                 int(self._usage_known(r['data']) and r['data']['usage']['total_tokens'] > 0))
                             for identifier, r in legacy_latest.items()}
            calls += sum(legacy_called.values())
            tokens += sum(r['data'].get('usage', {}).get('total_tokens', 0) or 0 for r in legacy_latest.values()
                          if self._usage_known(r['data']))
            unknown = any(r['data'].get('provider_called') and not self._usage_known(r['data'])
                          for r in attempts.values())
            unknown = unknown or any(legacy_called[identifier] and (not self._usage_known(r['data'])
                                  or legacy_dispatch.get(identifier, 0) > 1)
                                  for identifier, r in legacy_latest.items())
            times = [r['data']['started_at'] for r in list(attempts.values()) + list(legacy_latest.values())
                     if type(r['data'].get('started_at')) in (int, float)]
            first = min(times, default=time())
            if unknown:
                return 'limited', None
            if calls >= auth.max_calls or tokens >= auth.max_tokens or time() - first >= auth.max_seconds:
                return 'limited', None
            # One active dispatch also prevents two calls from each receiving
            # the full remaining aggregate token allowance.
            if any(r['data']['state'] in ACTIVE for r in attempts.values()):
                return 'pending', None
            data = {'ledger': LEDGER, 'authorization_id': auth.authorization_id,
                    'operation_id': operation_id, 'request_digest': request_digest,
                    'attempt_id': uuid4().hex, 'state': 'reserved', 'started_at': time(),
                    'provider_called': False, 'usage': {}, 'remaining_tokens': auth.max_tokens - tokens,
                    'remaining_seconds': max(0, auth.max_seconds - (time() - first))}
            claim = record('job', identifier, data, parents=[old['revision']] if old else [],
                           access=[auth.principal], actor=auth.principal)
            receipt = self.store.commit(operation_id + ':reserve:' + data['attempt_id'], [claim],
                                        expected_head=head, actor=auth.principal,
                                        metadata={'kind': 'budget_reservation', 'authorization_id': auth.authorization_id})
            if receipt['status'] == 'accepted':
                return 'accepted', claim
            if receipt['status'] != 'conflict':
                return receipt['status'], None
        return 'conflict', None

    def _update_ledger(self, claim, state, *, usage=None, provider_called=False):
        if claim is None:
            return {'status': 'accepted'}
        auth = self.authorization
        for _ in range(8):
            head = self.store.head
            old = self.store.get(claim['id'], principal=auth.principal)
            if old['data']['attempt_id'] != claim['data']['attempt_id']:
                return {'status': 'conflict'}
            data = dict(old['data'], state=state, provider_called=provider_called, usage=deepcopy(usage or {}))
            updated = record('job', old['id'], data, parents=[old['revision']], access=old['access'], actor=auth.principal)
            receipt = self.store.commit('budget-update:' + updated['revision'], [updated],
                                        expected_head=head, actor=auth.principal, metadata={'kind': 'budget_checkpoint'})
            if receipt['status'] != 'conflict':
                return receipt
        return {'status': 'conflict'}

    def _authorized_payload(self, payload):
        """Rebuild all outgoing content from exact currently allowed revisions."""
        auth = self.authorization
        available = {r['revision']: r for r in self.store.list_records(principal=auth.principal, latest=False)}
        seen, assertion_ids = set(), set()
        def exact(item):
            try:
                current = self.store.get(item['id'], principal=auth.principal, revision=item['revision'])
            except KeyError:
                raise PermissionError('generation input is unavailable') from None
            if current != item:
                raise PermissionError('generation input differs from canonical revision')
            if current['revision'] not in seen:
                seen.add(current['revision'])
                if current['type'] == 'assertion':
                    assertion_ids.add(current['id'])
                for ref in current['refs']:
                    if ref not in available:
                        raise PermissionError('generation dependency is unavailable')
                    exact(available[ref])
            return deepcopy(current)
        safe = deepcopy(payload)
        safe['assertions'] = [exact(a) for a in payload['assertions']]
        old = payload.get('previous_model')
        safe['previous_model'] = exact(old) if old else None
        safe['separation_preferences'] = [exact(p) for p in payload.get('separation_preferences', [])]
        contexts = []
        for context in payload.get('source_context', []):
            source = available.get(context.get('revision'))
            if not source or source['type'] != 'source' or source['id'] != context.get('source_id'):
                raise PermissionError('generation source context is unavailable')
            source = exact(source)
            contexts.append({'source_id': source['id'], 'revision': source['revision'],
                             'origin': source['data']['origin'], 'inspected_extent': source['data']['inspected_extent'],
                             'metadata': source['data'].get('metadata', {}), 'lineage': source['data'].get('lineage', {})})
        if contexts != payload.get('source_context', []):
            raise PermissionError('generation source context changed')
        safe['source_context'] = contexts
        auth.permits(list(assertion_ids))
        if len(canonical(safe).encode('utf-8')) > auth.max_input_bytes:
            raise BudgetExceeded('input byte budget exhausted')
        return safe

    def _accepted_result(self, operation_id, model_id):
        """Recover immutable output without taking ownership of another attempt."""
        auth = self.authorization
        try:
            completed = self.store.receipt(operation_id + ':accept')
            self.store.get('generation:' + operation_id, principal=auth.principal)
            selected = next(r for r in completed['proposal']
                            if r['type'] == 'model' and r['id'] == model_id)
            self.store.get(model_id, principal=auth.principal, revision=selected['revision'])
            if completed['status'] != 'accepted':
                raise ValueError('completed dispatch has no accepted model')
        except (KeyError, ValueError, StopIteration):
            return {'status': 'failed', 'operation_id': operation_id,
                    'error_type': 'CompletedResultUnavailable'}
        return {'status': 'accepted', 'operation_id': operation_id,
                'model_id': model_id, 'revision': selected['revision']}

    def run(self, model_id, assertion_ids, *, operation_id, question, expected_revision=None):
        auth = self.authorization
        auth.permits(assertion_ids)
        assertions = [self.store.get(i, principal=auth.principal) for i in assertion_ids]
        refs = [a['revision'] for a in assertions]
        identity = digest({'model_id': model_id, 'assertion_ids': assertion_ids,
                           'question': question, 'expected_revision': expected_revision})
        try:
            previous = self.store.get('job:' + operation_id, principal=auth.principal)
        except KeyError:
            previous = None
        if previous and previous['data']['request_digest'] != identity:
            raise ValueError('operation ID reused with a different run request')
        if previous and previous['data']['state'] == 'accepted' and previous['data'].get('result'):
            # Replay does not overwrite actual prior usage with an empty value.
            self.store.get('generation:' + operation_id, principal=auth.principal)
            self.store.get(model_id, principal=auth.principal)
            return deepcopy(previous['data']['result'])
        data = {'authorization_id': auth.authorization_id, 'request_digest': identity,
                'budget_accounting': LEDGER,
                'started_at': time(), 'input_revisions': refs, 'model_id': model_id,
                'provider': deepcopy(self.provider.info), 'usage': {},
                'limits': {'calls': auth.max_calls, 'tokens': auth.max_tokens, 'seconds': auth.max_seconds}}
        worker = self
        class AuthorizedProvider:
            info = worker.provider.info
            disclosure_authorized = True
            usage = {}
            reservation = None
            provider_called = False
            def generate(self, payload):
                status, self.reservation = worker._reserve(operation_id, identity)
                if status != 'accepted':
                    raise _DispatchStopped(status)
                data['budget_attempt_id'] = self.reservation['data']['attempt_id']
                checkpoint = worker._save(operation_id, 'dispatching', data, refs)
                if checkpoint['status'] != 'accepted':
                    raise _DispatchStopped(checkpoint['status'])
                dispatch = worker._update_ledger(self.reservation, 'dispatching')
                if dispatch['status'] != 'accepted':
                    raise _DispatchStopped(dispatch['status'])
                # No semantic write occurs after this check before callback.
                safe = worker._authorized_payload(payload)
                data['payload_manifest'] = {'sha256': digest(safe), 'bytes': len(canonical(safe).encode('utf-8')),
                                            'assertion_ids': [a['id'] for a in safe['assertions']]}
                remaining = self.reservation['data']['remaining_seconds'] - (time() - self.reservation['data']['started_at'])
                if remaining <= 0:
                    raise BudgetExceeded('run wall-clock budget exhausted')
                if hasattr(worker.provider, 'token_limit'):
                    worker.provider.token_limit = self.reservation['data']['remaining_tokens']
                    worker.provider.timeout_seconds = remaining
                old_guard = getattr(worker.provider, 'before_disclosure', None)
                if hasattr(worker.provider, 'before_disclosure'):
                    worker.provider.before_disclosure = worker._authorized_payload
                self.provider_called = True
                try:
                    return worker.provider.generate(safe)
                finally:
                    self.usage = deepcopy(getattr(worker.provider, 'usage', {}))
                    if not self.usage and worker.provider.info.get('kind') == 'scripted_test_double':
                        self.usage = {'total_tokens': 0, 'telemetry_available': True,
                                      'source_type': 'SCRIPTED_TEST_DOUBLE_NO_TOKENS'}
                    if hasattr(worker.provider, 'before_disclosure'):
                        worker.provider.before_disclosure = old_guard
        proxy = AuthorizedProvider()
        started = monotonic()
        try:
            result = integrate(self.store, model_id, assertion_ids, provider=proxy,
                               operation_id=operation_id, question=question,
                               principal=auth.principal, expected_revision=expected_revision)
        except _DispatchStopped as error:
            if error.status == 'completed':
                # Recover exact accepted output without rewriting job or cost
                # records, including the interval before the winning worker's
                # ordinary accepted checkpoint is saved.
                return self._accepted_result(operation_id, model_id)
            result = {'status': error.status, 'operation_id': operation_id}
        except BudgetExceeded:
            result = {'status': 'limited', 'operation_id': operation_id}
        except Exception as error:
            data['error_type'] = type(error).__name__
            result = {'status': 'failed', 'operation_id': operation_id, 'error_type': type(error).__name__}
        if proxy.reservation is None and result['status'] == 'accepted':
            # Integration can see the accepted artifact while its dispatcher
            # has yet to write cost/job completion. Do not finalize its attempt.
            return self._accepted_result(operation_id, model_id)
        data.update(usage=deepcopy(proxy.usage), elapsed_seconds=monotonic() - started, result=deepcopy(result))
        ceiling = proxy.reservation['data']['remaining_tokens'] if proxy.reservation else auth.max_tokens
        elapsed_ceiling = proxy.reservation['data']['remaining_seconds'] if proxy.reservation else auth.max_seconds
        total = proxy.usage.get('total_tokens')
        data['over_budget'] = (type(total) is int and total > ceiling) or data['elapsed_seconds'] > elapsed_ceiling
        # No source refs in the ledger: actual cost remains writable after revoke.
        finish = self._update_ledger(proxy.reservation, result['status'], usage=proxy.usage,
                                     provider_called=proxy.provider_called)
        checkpoint = self._save(operation_id, result['status'], data, refs)
        if finish['status'] != 'accepted':
            return {'status': finish['status'], 'operation_id': operation_id}
        if checkpoint['status'] != 'accepted' and result['status'] != 'failed':
            return {'status': checkpoint['status'], 'operation_id': operation_id}
        return result
