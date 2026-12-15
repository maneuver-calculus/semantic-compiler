"""Publish a study comparison only after each member release verifies."""
import json
import re
from pathlib import Path

from . import pipeline, publish, review


def read_cases(study):
    study = publish.resolve(study)
    manifest = publish.verify(study)
    if manifest.get("kind") != "study":
        raise ValueError("expected a verified MC study")
    paths = {}
    for line in (study / "cases.jsonl").read_text(encoding="utf-8").splitlines():
        case = json.loads(line)
        ident = case["release_id"]
        if not re.fullmatch("[0-9a-f]{64}", ident):
            raise ValueError("invalid member release ID")
        path = study.parent.parent / "releases" / ident
        release = publish.verify(path)
        technique = release["scope"]["technique"]
        if technique != case["technique"] or technique in paths:
            raise ValueError("member release scope differs")
        paths[technique] = path
    return paths


def build(root, store, bundle=None, replay_from=None, transport="urllib"):
    root = Path(root)
    config = json.loads((pipeline.SAMPLE / "study.json").read_text(encoding="utf-8"))
    previous = read_cases(replay_from) if replay_from else {}
    if replay_from and set(previous) != set(config):
        raise ValueError("replay study case selection differs from configuration")
    paths = []
    for technique, case in config.items():
        paths.append(pipeline.run(store, root / "releases", bundle=bundle,
                                  selection=pipeline.SAMPLE / case["selection"] if bundle else None,
                                  technique=technique, replay_from=previous.get(technique), transport=transport))
    md, html = review.render_review(paths, releases_prefix="../../releases")
    cases = [{"technique": technique, "release_id": path.name} for technique, path in zip(config, paths)]
    return publish.save(root / "studies", {"cases": cases},
                        {"kind":"study", "scope":list(config), "profile":"MC defensive evidence POC",
                         "acquisition_mode":"replay" if replay_from else "live",
                         "selection_manifest_sha256":publish.digest((pipeline.SAMPLE / "study.json").read_bytes())},
                        {"packet.html":html, "packet.md":md})
