"""Public interfaces, frozen resources and a fully offline synthetic review."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from mc_atlas import MappingProject, examples, read_atlas
from mc_atlas.cli import main
from mc_atlas.tag_map import render
import test_tagging as fixture


class Examples(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.project = MappingProject("T1614.001", self.base / "maps")

    def test_replay_and_render(self):
        totals = [0] * 5
        for example in examples():
            project = MappingProject(example["technique"], self.base)
            project.copy_example()
            release = project.release()
            atlas = project.atlas()
            group, = atlas["techniques"]
            self.assertEqual(project.verify()["release_id"], release.name)
            from mc_atlas.presentation import HTML_NOTICE
            original = (release / "map.html").read_text(encoding="utf-8")
            self.assertEqual(render(atlas), original.replace("</footer>", HTML_NOTICE + "</footer>"))
            self.assertEqual(len(project.maneuvers()), len(group["cores"]))
            self.assertEqual(len(project.procedures()), group["counts"]["procedures"])
            counts = group["counts"]
            for i, n in enumerate([counts["procedures"], counts["memberships"], len(group["cores"]),
                                   counts["citation_edges"], counts["unplaced"]]):
                totals[i] += n
        self.assertEqual(totals, [583, 768, 26, 784, 6])

    def test_round_trip_and_immutable_publication(self):
        p = self.project
        p.copy_example()
        with self.assertRaises(FileExistsError):
            p.copy_example()
        saved = p.export(self.base / "review.json", "review")
        atlas = p.export(self.base / "data.json")
        self.assertEqual(read_atlas(atlas), p.atlas())
        first = p.review()
        first["maneuvers"][0]["name"] = "Revised draft <test>"
        p.save_review(first)
        self.assertIn("Revised draft &lt;test&gt;", p.preview().read_text(encoding="utf-8"))
        self.assertEqual(read_atlas(atlas), p.atlas())
        p.import_review(saved)
        self.assertEqual(p.review(), json.loads(saved.read_bytes()))
        with self.assertRaises(FileExistsError):
            p.export(p.release() / "atlas.json", "review")
        bad = p.review()
        bad["procedures"][0]["revision"] = "stale"
        with self.assertRaisesRegex(ValueError, "stale"):
            p.save_review(bad)
        self.assertEqual(p.review(), json.loads(saved.read_bytes()))

    def test_wrong_technique_corrupt_data_and_invalid_paths(self):
        with self.assertRaises(ValueError):
            MappingProject("../T1124", self.base)
        self.project.copy_example()
        atlas = self.project.atlas()
        atlas["schema"] = "unknown"
        target = self.base / "invalid.json"
        target.write_text(json.dumps(atlas))
        with self.assertRaisesRegex(ValueError, "schema"):
            read_atlas(target)
        (self.project.release() / "map.html").write_text("changed")
        with self.assertRaisesRegex(ValueError, "hash"):
            self.project.verify()
        (self.project.folder / "releases/CURRENT").write_text("../../other")
        with self.assertRaisesRegex(ValueError, "CURRENT"):
            self.project.release()

    def test_commands(self):
        args = ["T1614.001", "--root", str(self.project.workspace)]
        with redirect_stdout(StringIO()) as output:
            main(["example", *args])
            main(["status", *args])
            main(["verify", *args])
            main(["preview", *args])
            main(["export", *args, "--out", str(self.base / "copy.json")])
            main(["open", "T1082", "--no-browser"])
        self.assertIn("map.html", output.getvalue())
        self.assertEqual(read_atlas(self.base / "copy.json"), self.project.atlas())
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()) as err:
            main(["init", "T1124", "--bundle", str(self.base / "absent")])
        self.assertIn("--bundle", err.getvalue())

    def test_citation_and_assignment_integrity(self):
        self.project.copy_example()
        atlas = self.project.atlas()
        group, = atlas["techniques"]
        target = self.base / "change.json"
        group["counts"]["placed"] += 1
        target.write_text(json.dumps(atlas))
        with self.assertRaisesRegex(ValueError, "placed"):
            read_atlas(target)
        group["counts"]["placed"] -= 1
        edge = next(e for row in group["procedures"] for e in row["citations"] if e["warrants"])
        atlas["fetches"][edge["fetch"]]["edition"] = "unrelated"
        target.write_text(json.dumps(atlas))
        with self.assertRaisesRegex(ValueError, "edition"):
            read_atlas(target)

    def test_stale_reread_refused_before_replacing_review(self):
        self.project.copy_example()
        changed = self.project.review()
        changed["rereads"] = [dict(citation_id="unknown", edition="f" * 64,
                                   locator="first", reason="Tighten scope")]
        with self.assertRaisesRegex(ValueError, "reread"):
            self.project.save_review(changed)
        self.assertNotEqual(self.project.review(), changed)


class Workflow(TestCase):
    def test_screen_review_and_publish(self):
        case = fixture.TagTest()
        self.addCleanup(case.doCleanups)
        case.setUp()
        args = case.args
        p = MappingProject(fixture.T, args.root, bundle=args.bundle, cache=args.cache)
        case.review["maneuvers"].pop()
        case.review["maneuvers"][0]["unknowns"] = []
        p.save_review(case.review)
        with patch("subprocess.run", side_effect=AssertionError("network or external program")):
            status = p.screen(offline=True)
        self.assertEqual(status["awaiting_review"], 1)
        edge, = p.candidates()
        case.first["notes"].append(dict(kind="note", citation_id=edge["citation_id"],
                                        reason="No clear attribution."))
        p.save_review(case.review)
        self.assertEqual(p.status()["awaiting_review"], 0)
        self.assertTrue(p.preview().is_file())
        release = p.publish()
        self.assertEqual(p.verify()["release_id"], release.name)
        previous_zip = (p.folder / "T9999-map.zip").read_bytes()
        case.review["maneuvers"][0]["name"] = "Updated draft"
        p.save_review(case.review)
        with patch("mc_atlas.tagging.ZipFile", side_effect=OSError("packet failed")):
            with self.assertRaisesRegex(OSError, "packet failed"):
                p.publish()
        self.assertEqual(release, p.release())
        self.assertEqual(previous_zip, (p.folder / "T9999-map.zip").read_bytes())
        case.review["maneuvers"][0]["name"] = "read"
        p.save_review(case.review)
        new = MappingProject(fixture.T, args.root / "second", bundle=args.bundle)
        new.initialize(from_atlas=release)
        self.assertEqual(new.review()["screen_terms"], ["observation"])
        # The atlas makes the two shorthand defaults explicit on reimport.
        expected = p.procedures()
        expected[0]["tags"][0].update(catalog=True, warrants=[])
        self.assertEqual(new.procedures(), expected)
        self.assertEqual(new.maneuvers(), p.maneuvers())
        case.review["screen_terms"] = ["other"]
        p.save_review(case.review)
        self.assertFalse(p.status()["screen_current"])
        with self.assertRaisesRegex(ValueError, "screen"):
            p.candidates()
        with self.assertRaisesRegex(ValueError, "current terms"):
            p.publish()
        self.assertEqual(release, p.release())
