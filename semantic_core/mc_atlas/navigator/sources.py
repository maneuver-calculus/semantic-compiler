"""HTML transport for checked, revision-selected maps."""
from base64 import b64encode
from gzip import compress
import os
from urllib.parse import quote

from ..corpus import MappingCorpus, encoded, _snapshot  # compatibility for cache diagnostics
from ..tag_map import graphic


def _pack(raw):
    return b64encode(compress(raw, compresslevel=4, mtime=0)).decode("ascii")


def collect(index, *, root, examples, atlases, bundle, select, output, enterprise):
    corpus = MappingCorpus(root, enterprise=enterprise, examples=examples and not enterprise,
                           atlases=atlases, bundle=bundle, select=select, index=index)
    blocks = []
    for tid, key, data in corpus.items(revisions=True):
        group, = data["techniques"]
        version = corpus.versions[tid][key]
        version["terms"] = " ".join(c.get("name","") for c in group["cores"]).lower()
        path = corpus.paths.get(key)
        if path and output and path.drive == output.drive:
            target = path / ("map.html" if (path / "map.html").exists() else "atlas.html")
            for origin in version["origins"]:
                if origin["release"] == path.name:
                    origin["link"] = quote(os.path.relpath(target, output.parent).replace(os.sep, "/"))
        blocks.append(f'<script type="application/octet-stream" id="atlas-{key}">{_pack(encoded(data))}</script>')
        if data["schema"] == "mc-tag-atlas/1":
            svg = graphic(group).encode()
            blocks.append(f'<script type="application/octet-stream" id="map-{key}">{_pack(svg)}</script>')
    return corpus, "".join(blocks)
