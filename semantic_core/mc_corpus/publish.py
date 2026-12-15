"""Stage, content-address and verify portable releases before moving CURRENT."""
import errno
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")


def resolve(path):
    path = Path(path)
    if (path / "CURRENT").is_file():
        head = (path / "CURRENT").read_text(encoding="ascii").strip()
        if not re.fullmatch("[0-9a-f]{64}", head):
            raise ValueError("invalid release ID in CURRENT")
        return path / head
    return path


def read_manifest(path):
    return json.loads((path / "manifest.json").read_bytes())


def verify(path):
    path = Path(path)
    manifest = read_manifest(path)
    release_id = manifest.pop("release_id")
    if digest(canonical(manifest)) != release_id or release_id != path.name:
        raise ValueError("manifest digest or release directory differs from release ID")
    expected = set(manifest["files"]) | {"manifest.json"}
    if expected != {f.name for f in path.iterdir()}:
        raise ValueError("release inventory differs from manifest")
    for name, expected_hash in manifest["files"].items():
        file = path / name
        if file.is_symlink() or not file.is_file() or digest(file.read_bytes()) != expected_hash:
            raise ValueError(f"file verification failed for {name}")
    for name, expected_count in manifest["counts"].items():
        if len((path / (name + ".jsonl")).read_bytes().splitlines()) != expected_count:
            raise ValueError(f"row count differs for {name}")
    return {**manifest, "release_id": release_id}


def save(root, tables, metadata, documents):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root, prefix=".stage-") as temp:
        stage = Path(temp) / "release"
        stage.mkdir()
        for name, rows in tables.items():
            if not re.fullmatch("[a-z_]+", name):
                raise ValueError("invalid table name")
            (stage / (name + ".jsonl")).write_bytes(b"".join(canonical(row) for row in rows))
        for name, content in documents.items():
            if name not in {"packet.md", "packet.html", "profile.json"}:
                raise ValueError("invalid document name")
            (stage / name).write_text(content, encoding="utf-8")
        manifest = {**metadata, "schema": "mc-evidence-sample/1",
                    "counts": {k: len(v) for k, v in tables.items()},
                    "files": {f.name: digest(f.read_bytes()) for f in stage.iterdir()}}
        release_id = digest(canonical(manifest))
        (stage / "manifest.json").write_bytes(canonical({**manifest, "release_id": release_id}))
        destination = root / release_id
        try:
            stage.rename(destination)
        except OSError as exc:
            if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                raise
        verify(destination)
        head = Path(temp) / "head"
        head.write_text(release_id + "\n", encoding="ascii")
        os.replace(head, root / "CURRENT")
    return destination
