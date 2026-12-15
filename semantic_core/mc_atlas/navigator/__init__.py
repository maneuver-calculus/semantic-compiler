"""Offline ATT&CK matrix over verified MC projections."""
from ..presentation import LICENSE
from datetime import date
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from .inputs import load
from .matrix import matrix
from .sources import collect

ASSETS = Path(__file__).parent


def _safe(value):
    return value.replace("<", "\\u003c")


def render_navigator(*, root="mappings", bundle=None, examples=True, atlases=(), evidence=(),
                     select=None, demo=False, platform="", environment="", output=None,
                     gallery=None, enterprise=None):
    """Return a complete HTML snapshot. output anchors optional relative map links."""
    index = matrix(bundle)
    output = Path(output).resolve() if output else None
    if enterprise is None:
        enterprise = examples and not demo
    if demo and evidence:
        raise ValueError("Keep research evidence separate from demonstration fixtures")
    if demo:
        from .demo import fixtures
        evidence = [fixtures(index)]
    elif root is not None:
        evidence = [*sorted((Path(root) / "evidence").glob("*.json")), *evidence]
    facts = load(evidence, index, demo)
    if platform and not any(platform in r["platforms"] for r in index["rows"].values()):
        raise ValueError("Unknown platform")
    envs = facts["environments"]
    if environment and environment not in envs:
        raise ValueError("Unknown environment")
    if gallery and (":" in gallery or gallery.startswith(("/", "\\")) or gallery.strip() != gallery):
        raise ValueError("Use a local relative gallery path")
    corpus, blocks = collect(index, root=root, examples=examples, atlases=atlases,
        bundle=bundle, select=select or {}, output=output, enterprise=enterprise)
    from .matrix import roster
    for row in index["rows"].values():
        row["empty"] = row["roster"] == roster([])
    model = dict(attackLicense=LICENSE, index=index, versions=corpus.versions, chosen=corpus.chosen, facts=facts, demo=demo,
                 revision=corpus.revision,
                 platform=platform, environment=environment or (envs[0] if envs else ""),
                 date=date.today().isoformat(), gallery=gallery)

    def asset(name):
        return (ASSETS / name).read_text(encoding="utf-8")

    data = _safe(json.dumps(model, ensure_ascii=False, separators=(",", ":")))
    return (asset("shell.html").replace("/*STYLE*/", asset("navigator.css"))
            .replace("/*ENGINE*/", asset("engine.js")).replace("/*APP*/", asset("import.js") + "\n" + asset("app.js"))
            .replace("<!--DATA-->", f'<script type="application/json" id="data">{data}</script>'+blocks))


def write_navigator(out="navigator.html", **options):
    """Atomically generate a local HTML file, preserving the old file on errors."""
    dest = Path(out)
    if dest.suffix.lower() not in (".html", ".htm"):
        raise ValueError("Use an HTML destination")
    html = render_navigator(output=dest, **options)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=dest.parent, delete=False) as temp:
        try:
            temp.write(html.encode("utf-8"))
            temp.close()
            Path(temp.name).replace(dest)
        finally:
            Path(temp.name).unlink(missing_ok=True)
    return dest
