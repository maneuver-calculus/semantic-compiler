"""One editable project per exact technique, alongside immutable atlas releases."""
import json
from pathlib import Path
import shutil
import tempfile

from . import inventory, release, tagging
from .acquire import digest
from .assemble import require

FORMATS = {"json": "atlas.json", "markdown": "atlas.md", "html": "atlas.html",
           "map": "map.html", "review": "review.json"}


def _example(technique):
    require(technique in inventory.TECHNIQUES, "unknown example, see mc-map examples")
    return tagging.DATA / "examples" / technique


def examples():
    """Return summaries computed from the three installed, verified atlases."""
    result = []
    for t in sorted(inventory.TECHNIQUES):
        group, = release.read_atlas(_example(t) / "releases")["techniques"]
        result.append(dict(technique=t, name=group["name"], maneuvers=len(group["cores"]),
                           **group["counts"]))
    return result


def example_map(technique):
    """Return the read-only path for a bundled connected map."""
    target = release.resolve(_example(technique) / "releases")
    release.verify(target)
    return target / "map.html"


def _write_new(target, data):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(data)
    return target


class MappingProject:
    """Manage review.json and read published evidence without changing compiler state."""

    def __init__(self, technique, workspace="mappings", *, bundle=None, cache=tagging.CACHE):
        self.technique = tagging.technique_id(technique)
        self.workspace = Path(workspace)
        self.folder = self.workspace / technique
        self.bundle = Path(bundle) if bundle is not None else None
        self.cache = Path(cache)

    def _run(self, stage, **options):
        return tagging.run_stage(stage, self.technique, self.workspace, bundle=self.bundle,
                                 cache=self.cache, **options)

    def copy_example(self):
        """Copy a reviewed project and its original release to a new local directory."""
        source = _example(self.technique)
        if self.folder.exists():
            raise FileExistsError(f"Project already exists at {self.folder}")
        manifest = release.verify(source / "releases", self.bundle)
        rows = tagging.project_rows(source, self.bundle)
        review = source / "review.json"
        require(digest(review.read_bytes()) == manifest["inputs"][self.technique + ".review.json"],
                "example review hash mismatch")
        tagging.validate(tagging.load(review), rows, final=True)
        self.workspace.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.workspace) as tmp:
            staged = Path(tmp) / self.technique
            shutil.copytree(source, staged)
            staged.rename(self.folder)
        return self.folder

    def initialize(self, *, from_atlas=None, installed=False, corpus=None):
        """Create a pinned roster and draft, optionally restoring a reviewed atlas."""
        if installed or corpus is not None:
            from .revision import initialize
            require(not from_atlas, "Select a corpus or a source-backed atlas")
            return initialize(self, corpus)
        self._run("init", from_atlas=from_atlas)
        return self.folder / "review.json"

    def screen(self, *, offline=False, pdftotext=None):
        """Collect candidate passages. Online runs can request uncached public URLs."""
        return self._run("screen", offline=offline, pdftotext=pdftotext)

    def status(self):
        """Validate decisions and refresh the queue for a current screen."""
        return self._run("status")

    def candidates(self):
        """Read every screened edge, including inaccessible and unmatched sources."""
        require(self.status()["screen_current"], "missing or stale screen, run screen first")
        path = self.folder / ".work" / (self.technique + ".candidates.jsonl")
        return [json.loads(line) for line in path.read_bytes().splitlines()]

    def catalog(self):
        return tagging.project_rows(self.folder, self.bundle)

    def review(self):
        """Return an editable copy. Persist it explicitly with save_review."""
        review = tagging.load(self.folder / "review.json")
        tagging.validate(review, self.catalog())
        return review

    def maneuvers(self):
        return self.review()["maneuvers"]

    def procedures(self):
        return self.review()["procedures"]

    def save_review(self, review):
        """Validate before atomically replacing the working decisions."""
        rows = self.catalog()
        tagging.validate(review, rows)
        path = self.folder / "review.json"
        tagging.save(path, review)
        return path

    def import_review(self, path):
        return self.save_review(tagging.load(Path(path)))

    def preview(self):
        self._run("preview")
        return self.folder / "preview.html"

    def publish(self):
        """Publish a reviewed snapshot locally and return its digest directory."""
        return self._run("publish")["release"]

    def release(self):
        root = self.folder / "releases"
        if not (root / "CURRENT").is_file():
            raise FileNotFoundError(f"No published release for {self.technique}. Use preview for a draft.")
        return release.resolve(root)

    def verify(self):
        manifest = release.verify(self.release(), self.bundle)
        require(manifest["techniques"] == [self.technique], "wrong technique in release")
        return manifest

    def atlas(self):
        """Return a checked published atlas, including memberships, variants and citations."""
        data = release.read_atlas(self.release(), self.bundle)
        require([g["id"] for g in data["techniques"]] == [self.technique], "wrong technique in release")
        return data

    def export(self, path, format="json"):
        """Export the verified data or render a standalone report with attribution."""
        require(format in FORMATS, "choose a format from " + ", ".join(FORMATS))
        if format == "review":
            self.review()
            source = self.folder
        else:
            source = self.folder / "releases" / self.verify()["release_id"]
        if format in ("html", "markdown", "map"):
            from . import render_html, render_md, tag_map
            renderer = {"html": render_html, "markdown": render_md, "map": tag_map}[format]
            return _write_new(path, renderer.render(self.atlas()).encode("utf-8"))
        return _write_new(path, (source / FORMATS[format]).read_bytes())

    def render(self, path):
        """Rebuild the published connected map in a new standalone HTML file."""
        from .tag_map import render
        return _write_new(path, render(self.atlas()).encode("utf-8"))
