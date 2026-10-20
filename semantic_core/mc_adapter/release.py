"""Current-release-only input interface. No evaluator or source-tree imports."""
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

T0_SHA = '75391cf8947792000a4ed1df5de3fbb2565de85bb56d7210c10802c6780d5967'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode('utf-8')


def sha(value):
    return hashlib.sha256(value).hexdigest()


def digest(value):
    return sha(canonical(value))


def require(test, message):
    if not test:
        raise ValueError(message)


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, 'duplicate JSON key: ' + key)
        result[key] = value
    return result


def loads(value):
    return json.loads(value, object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError('non-finite JSON')))


def private_fields(value):
    if isinstance(value, dict):
        for key, item in value.items():
            require(key.lower() not in {'evaluator_only', 'oracle', 'hidden_truth', 'expected_answers',
                    'expected_reasoning', 'grading_key', 'private_key'}, 'private field: ' + key)
            private_fields(item)
    elif isinstance(value, list):
        for item in value:
            private_fields(item)


def check_orion(payload):
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)) == 22, 'duplicate/unexpected ORION members')
        for entry in archive.infolist():
            name = entry.filename
            path = PurePosixPath(name)
            require(not path.is_absolute() and '..' not in path.parts and '\\' not in name
                    and ':' not in name and not entry.is_dir(), 'unsafe ZIP member')
            require(not stat.S_ISLNK(entry.external_attr >> 16), 'ZIP link')
            require(not any(x in name.lower() for x in ('evaluator', 'oracle', 'hidden_truth')), 'private ZIP member')
        require(sha(payload) == T0_SHA, 'unregistered ORION archive')
        frontier = loads(archive.read('manifests/evidence_manifest.json'))
        require(frontier['orion_version'] == '0.3.1' and frontier['frontier'] == 'T0'
                and frontier['reference_point'] == 'defender', 'unregistered ORION frontier')
        require(len(frontier['files']) == 21 and set(frontier['files']) | {'manifests/evidence_manifest.json'} == set(names),
                'ORION manifest mismatch')
        return frontier


def validate_data(data):
    require(isinstance(data, dict) and set(data) == {'schema_version', 'source_type', 'mission_id', 'checkpoint_id',
            'orion', 'synthetic', 'control', 'source_pins'}, 'invalid input fields')
    private_fields(data)
    require(data['schema_version'] == 'mc-eval.input.v1' and data['source_type'] == 'DRY_RUN_STUB', 'invalid input version')
    require(data['checkpoint_id'] in ('C0', 'C1'), 'invalid checkpoint')
    require(set(data['synthetic']) == {'mission', 'catalog', 'observations'}, 'invalid synthetic fields')
    mission, catalog, observations = (data['synthetic'][x] for x in ('mission', 'catalog', 'observations'))
    require(isinstance(mission, dict) and mission['fixture_id'] == data['mission_id'], 'mission identity mismatch')
    require(mission['source_type'] == 'DRY_RUN_SYNTHETIC_THREAT_FIXTURE' and mission['authoritative'] is False
            and mission['real_threat_fidelity_evaluable'] is False and mission['source_package']['actual_threat_claims'] == [], 'unbounded mission')
    require(isinstance(mission['source_package']['source_assertions'], list)
            and all(isinstance(x, str) for x in mission['source_package']['source_assertions']), 'invalid source strings')
    require(isinstance(catalog, list) and catalog, 'empty catalog')
    ids = []
    for item in catalog:
        require(isinstance(item, dict) and item['source_type'] == 'DRY_RUN_STUB' and item['authoritative'] is False, 'unbounded catalog')
        require(isinstance(item['scenario_id'], str) and item['scenario_id'], 'invalid scenario ID')
        ids.append(item['scenario_id'])
        for key in ('behavior_description', 'expected_mechanism', 'expected_effect', 'expected_detector_relationship'):
            require(isinstance(item[key], str) and item[key], 'invalid catalog string')
        for key in ('prerequisites', 'expected_telemetry'):
            require(isinstance(item[key], list) and all(isinstance(x, str) for x in item[key]), 'invalid catalog array')
    require(len(ids) == len(set(ids)), 'ambiguous duplicate scenario ID')
    require(mission['mission_request']['scenario_id'] in ids, 'requested scenario absent; candidate selection refused')
    require(isinstance(observations, list) and len(observations) == (0 if data['checkpoint_id'] == 'C0' else 1), 'checkpoint observation mismatch')
    for observation in observations:
        require(observation['source_type'] == 'DRY_RUN_STUB' and observation['authoritative'] is False, 'unbounded observation')
        require(observation['scenario_id'] == mission['mission_request']['scenario_id']
                and observation['observation_id'] == mission['later_observation_reference'], 'unreleased/unrelated observation')
        for area, fields in {'execution': ['status'], 'behavioral_effect': ['outcome'], 'telemetry': ['status', 'record_refs'],
                             'detector': ['query_status', 'outcome']}.items():
            require(observation[area]['synthetic'] is True, 'non-synthetic observation')
            for field in fields:
                require(isinstance(observation[area][field], list if field == 'record_refs' else str), 'invalid observation field')
        require(observation['detector']['query_status'] != 'NOT_PERFORMED' or observation['detector']['outcome'] == 'UNKNOWN',
                'unperformed query cannot supply detector outcome')
    require(data['orion']['sha256'] == T0_SHA and data['orion']['file'] == 'orion.zip'
            and data['orion']['frontier'] == 'T0' and data['orion']['version'] == '0.3.1'
            and data['orion']['reference_point'] == 'defender', 'unregistered ORION reference')
    require(data['control']['source_paths_are_provenance_only'] is True
            and data['control']['tool_profile'] == 'PUBLIC_PAYLOAD_ONLY', 'invalid access profile')


@dataclass(frozen=True)
class PublicRelease:
    input_bytes: bytes
    orion_bytes: bytes
    manifest_bytes: bytes

    @property
    def data(self):
        return loads(self.input_bytes)

    @property
    def manifest(self):
        return loads(self.manifest_bytes)

    @property
    def input_digest(self):
        return digest(self.data)


def load_release(directory):
    path = Path(directory).absolute()
    for item in (path, *path.parents):
        require(not item.is_symlink() and not (getattr(item.lstat(), 'st_file_attributes', 0) & 0x400), 'release path traverses a link/reparse point')
    require(path.is_dir(), 'release must be directory')
    children = list(path.iterdir())
    require({x.name for x in children} == {'input.json', 'orion.zip', 'manifest.json'}, 'unexpected release files')
    for item in children:
        require(item.is_file() and not item.is_symlink()
                and not (getattr(item.lstat(), 'st_file_attributes', 0) & 0x400), 'release file is link/reparse point')
    release = PublicRelease(*( (path / name).read_bytes() for name in ('input.json', 'orion.zip', 'manifest.json')))
    validate_release(release)
    return release


def validate_release(release):
    manifest, data = release.manifest, release.data
    require(manifest['schema_version'] == 'mc-eval.release.v1'
            and set(manifest['files']) == {'input.json', 'orion.zip'}, 'invalid manifest')
    require(manifest['files'] == {'input.json': sha(release.input_bytes), 'orion.zip': sha(release.orion_bytes)}
            and manifest['input_digest'] == release.input_digest, 'release hash mismatch')
    validate_data(data)
    frontier = check_orion(release.orion_bytes)
    require(data['orion']['record_time_through'] == frontier['record_time_through'], 'frontier time mismatch')


def validate_transition(previous, current):
    require(previous['checkpoint_id'] == 'C0' and current['checkpoint_id'] == 'C1', 'only C0 to C1 append is registered')
    for field in ('mission_id', 'orion'):
        require(previous[field] == current[field], 'changed release ' + field)
    for field in ('mission', 'catalog'):
        require(previous['synthetic'][field] == current['synthetic'][field], 'changed release ' + field)
    for field in ('control', 'source_pins'):
        left, right = dict(previous[field]), dict(current[field])
        if field == 'control':
            left.pop('perturbation'); right.pop('perturbation')
        else:
            right.pop('observations_sha256', None)
        require(left == right, 'changed release ' + field)
