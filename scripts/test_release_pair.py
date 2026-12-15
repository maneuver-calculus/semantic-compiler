import tempfile
from pathlib import Path
import unittest
from release_pair import snapshot, names, verify, digest, encode, remote_status


class Pair(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dist = self.root / "dist"
        self.dist.mkdir()
        self.ctx = dict(dist=self.dist, version="0.1.0a3", commit="a" * 40, run_id="722", artifact_id="15")
        self.whl, self.src = [self.dist / name for name in names(self.ctx["version"])]
        self.whl.write_bytes(b"wheel")
        self.src.write_bytes(b"source")
        self.receipt = self.root / "release.json"
        self.original = snapshot(**self.ctx)
        self.receipt.write_bytes(encode(self.original))
        self.pin = digest(self.receipt.read_bytes())

    def run_check(self, **changes):
        return verify(self.receipt, self.pin, **(self.ctx | changes))

    def test_clean(self):
        self.assertEqual(self.original, self.run_check())

    def test_changed_artifact_or_regenerated_receipt(self):
        for path in self.whl, self.src:
            raw = path.read_bytes()
            path.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                self.run_check()
            self.receipt.write_bytes(encode(snapshot(**self.ctx)))
            with self.assertRaises(ValueError):
                self.run_check()
            path.write_bytes(raw)
            self.receipt.write_bytes(encode(self.original))

    def test_wrong_context(self):
        for key, value in [("commit","f"*40), ("commit","HEAD"), ("run_id","287"),
                           ("artifact_id","16"), ("version","0.1.0a4"), ("version","0.1.0a3\n")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.run_check(**{key:value})

    def test_empty_missing_or_extra(self):
        extra = self.dist / ".extra"
        extra.write_bytes(b"hidden")
        with self.assertRaises(ValueError):
            self.run_check()
        extra.unlink()
        self.whl.write_bytes(b"")
        with self.assertRaises(ValueError):
            self.run_check()
        self.whl.unlink()
        with self.assertRaises(ValueError):
            self.run_check()

    def test_link(self):
        alt = self.root / "elsewhere"
        self.whl.rename(alt)
        try:
            self.whl.symlink_to(alt)
        except OSError:
            self.skipTest("symlink privilege unavailable")
        with self.assertRaises(ValueError):
            self.run_check()

    def test_reconcile(self):
        files = self.original["sha256"]
        rows = list(files.items())
        self.assertEqual(remote_status(files, []), "absent")
        self.assertEqual(remote_status(files, rows[:1]), "partial")
        self.assertEqual(remote_status(files, reversed(rows)), "exact")
        for case in (rows * 2, [("other", "a"*64)], [(rows[0][0], "a"*64)]):
            with self.assertRaises(ValueError):
                remote_status(files, case)
