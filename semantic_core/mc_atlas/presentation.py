"""Distribution notices and scope labels for new views of immutable maps."""
from functools import lru_cache
from html import escape
from importlib.resources import files

from .catalog_index import matrix, roster

LICENSE = (files("mc_atlas") / "data" / "ATTACK-LICENSE.txt").read_text(encoding="utf-8")
HTML_NOTICE = ('<details><summary>MITRE ATT&amp;CK license</summary>'
               '<div style="white-space:pre-wrap">' + escape(LICENSE) + '</div></details>')
MD_NOTICE = "\n## MITRE ATT&CK license\n\n" + LICENSE


@lru_cache(maxsize=1)
def _rosters():
    return {tid: row["roster"] for tid, row in matrix()["rows"].items()}


def partial_scope(groups):
    partial = [g["id"] for g in groups if g["id"] in _rosters()
               and roster(p["id"] for p in g["procedures"]) != _rosters()[g["id"]]]
    if partial:
        return "Partial roster for " + ", ".join(partial) + ". Counts cover only the supplied procedures."
    return ""
