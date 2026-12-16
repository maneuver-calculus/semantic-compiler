"""Manifest roots for the reviewed r4-20261215-2 transition.

Keep this module independent of the producer and manifest-bound tool hashes.
No runtime path can create or change an approval.
"""

LOCKS = {
    "prepare": "9aedfbb188857eaee91c3a2468eabde2daa01f097dae4fa04b740406dfa79f09",
    "replay": "bf8e2f55446cc33783b83457b98d17d6142bbb5bd6c2fc8303167e14f2d33af8",
    "verify": "d2b1faae22cecdfde7a17320bad29c7815eb5b8a6cb7559f36713329d688a08c"
}


def execute(stage, doc, base, out, source_root, previous, checks):
    from . import production_frozen_runner
    return production_frozen_runner.execute(stage, doc, base, out, source_root, previous, checks)
