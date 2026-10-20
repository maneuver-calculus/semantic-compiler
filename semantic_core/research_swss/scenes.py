"""Persisted navigation with authorized, generation-free projection."""
from .contracts import record
from .operations import request_identity, replay_receipt


def save_scene(store, model_id, *, operation_id, principal='owner', selected=None,
               route=None, mode='exploratory', next_start='Continue the active question', adopt=True):
    if mode not in ('exploratory', 'checked', 'hypothetical'):
        raise ValueError('unsupported scene mode')
    identity = request_identity('scene', principal, model_id=model_id, selected=selected,
                                route=route or [], mode=mode, next_start=next_start)
    prior = replay_receipt(store, operation_id, identity, principal)
    if prior is not None:
        return prior
    model = store.get(model_id, principal=principal)
    scene_id = 'scene:' + principal
    try:
        old = store.get(scene_id, principal=principal)
    except KeyError:
        old = None
    scene = record('scene', scene_id, {'model_id': model_id, 'model_revision': model['revision'],
                   'question': model['data']['question'], 'selected': selected, 'route': route or [],
                   'mode': mode, 'next_start': next_start}, parents=[old['revision']] if old else [],
                   refs=[model['revision']], access=[principal], actor=principal)
    return store.commit(operation_id, [scene], expected_head=store.head, actor=principal,
                        metadata={'request_digest': identity})


def project_scene(store, *, principal='owner', model_id=None, revision=None):
    models = store.list_records('model', principal=principal)
    scenes = store.list_records('scene', principal=principal)
    scene = next((s for s in scenes if s['id'] == 'scene:' + principal), None)
    model = None
    try:
        if model_id:
            model = store.get(model_id, principal=principal, revision=revision)
        elif scene:
            model = store.get(scene['data']['model_id'], principal=principal,
                              revision=scene['data']['model_revision'])
        elif models:
            model = models[0]
    except KeyError:
        scene = None
    latest = next((m for m in models if model and m['id'] == model['id']), None)
    return {'model': model, 'scene': scene,
            'models': [{'id': m['id'], 'revision': m['revision'], 'title': m['data']['title']} for m in models],
            'concepts': store.list_records('concept', principal=principal),
            'coverage': store.list_records('corpus', principal=principal),
            'author_artifacts': store.list_records('author_artifact', principal=principal),
            'uses': store.list_records('use', principal=principal),
            'freshness': {'changed': bool(latest and model and latest['revision'] != model['revision'])}}
