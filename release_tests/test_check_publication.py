"""Privacy scanner regressions use invented values assembled only in memory."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_publication.py"
SPEC = importlib.util.spec_from_file_location("publication_checker", SCRIPT)
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class PublicationScannerTests(unittest.TestCase):
    def test_only_exact_catalog_can_reconcile_published_path_examples(self):
        name = "mc_atlas/data/r4/catalog.json"
        catalog = SCRIPT.parents[1] / "semantic_core" / name
        data = catalog.read_bytes()
        good = CHECKER.Scanner()
        good.scan_bytes(name, data)
        self.assertFalse(good.issues or good.errors)
        self.assertEqual(good.report()["reviewed_public_catalog_path_examples"], {name: 18})
        for label, value in [(name, data+b" "), ("elsewhere.json", data),
                             (name, data+b"/Users/"+b"fixture-person/file")]:
            scanner = CHECKER.Scanner()
            scanner.scan_bytes(label, value)
            self.assertFalse(scanner.catalog_examples)
            self.assertIn((label, "personal_home_path"), scanner.issues)


    def test_real_looking_paths_are_detected_but_templates_are_allowed(self):
        account = "fixture-person"
        for prefix in ("C:" + "/Users/", "/home/", "/Users/"):
            self.assertIn("personal_home_path", {
                category for category, _, _ in CHECKER.findings(prefix + account + "/file.txt")
            })
        for example in ("C:/users/<user>/file.txt", "/home/<username>/file.txt",
                        "/Users/${USER}/file.txt", "C:/Users/user/project"):
            self.assertEqual(CHECKER.findings(example), [])

    def test_generic_scanner_has_no_organization_policy(self):
        scanner = CHECKER.Scanner()
        scanner.scan_bytes("synthetic.txt", b"Fictional Example Laboratory")
        self.assertEqual(scanner.report()["issues"], [])

    def test_credential_findings_never_print_the_credential(self):
        token = "ghp_" + "A1" * 20
        scanner = CHECKER.Scanner()
        scanner.scan_bytes("example.txt", ("token=" + token).encode())
        report = scanner.report()
        self.assertEqual(report["issues"], [{"path": "example.txt", "category": "credential"}])
        self.assertNotIn(token, json.dumps(report))
        self.assertNotIn(token, CHECKER.safe_label(token + ".txt"))

    def test_filenames_are_scanned_and_redacted(self):
        scanner = CHECKER.Scanner()
        scanner.scan_bytes("credentials.json", b"{}")
        self.assertEqual(scanner.report()["issues"], [{
            "path": "<redacted>", "category": "credential_filename",
        }])
        self.assertEqual(CHECKER.safe_label("candidate.whl!credentials.json"),
                         "candidate.whl!<redacted>")

    def test_serialized_inventory_root_outside_home_is_detected(self):
        example_root = "/srv/" + "invented-research"
        inventory = json.dumps({"workspace_root": example_root})
        self.assertEqual({category for category, _, _ in CHECKER.findings(inventory)},
                         {"local_inventory_path"})
        for root in ("synthetic://example", "/path/to/repository", "C:/Users/<user>/repo"):
            self.assertEqual(CHECKER.findings(json.dumps({"workspace_root": root})), [])

    def test_archive_members_are_scanned_without_extraction(self):
        output = io.BytesIO()
        private_path = "C:" + "/Users/" + "fixture-person" + "/notes.txt"
        with zipfile.ZipFile(output, "w") as archive:
            archive.writestr("nested/blob", private_path.encode("utf-16-le"))
            archive.writestr("private-repository-inventory.json", "{}")
        scanner = CHECKER.Scanner()
        scanner.scan_bytes("candidate.whl", output.getvalue())
        self.assertEqual({item["category"] for item in scanner.report()["issues"]},
                         {"personal_home_path", "private_inventory_filename"})
        self.assertNotIn("fixture-person", json.dumps(scanner.report()))

    def test_tar_links_and_traversal_are_rejected(self):
        output = io.BytesIO()
        with tarfile.open(fileobj=output, mode="w:gz") as archive:
            link = tarfile.TarInfo("link")
            link.type = tarfile.SYMTYPE
            link.linkname = "/outside"
            archive.addfile(link)
            entry = tarfile.TarInfo("../outside.txt")
            entry.size = 2
            archive.addfile(entry, io.BytesIO(b"ok"))
        scanner = CHECKER.Scanner()
        scanner.scan_bytes("candidate.tar.gz", output.getvalue())
        self.assertEqual({item["category"] for item in scanner.report()["issues"]},
                         {"linked_archive_member", "unsafe_archive_path"})

    def test_corrupt_archive_is_incomplete(self):
        scanner = CHECKER.Scanner()
        scanner.scan_bytes("candidate.whl", b"not an archive")
        self.assertEqual(scanner.report()["status"], "incomplete")
        self.assertEqual(scanner.report()["errors"][0]["category"], "unreadable_archive")

    def test_excluded_directories_and_clean_cli(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".git").mkdir()
            (root / ".git" / "credentials.json").write_text("{}")
            (root / "NOTICE").write_text("Copyright 2026 Example Author")
            (root / "contact.txt").write_text("12345+example@users.noreply.github.com")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = CHECKER.main([str(root)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output.getvalue())["scanned_files"], 2)
            self.assertNotIn(temporary, output.getvalue())

    def test_cloud_paths_and_size_limit(self):
        scanner = CHECKER.Scanner()
        cloud = "/" + "iCloud" + "Drive" + "/notes.txt"
        scanner.scan_bytes("blob", cloud.encode())
        self.assertEqual({item["category"] for item in scanner.report()["issues"]},
                         {"personal_cloud_path"})
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "oversized"
            path.write_bytes(b"x" * 9)
            original = CHECKER.MAX_FILE_BYTES
            try:
                CHECKER.MAX_FILE_BYTES = 8
                scanner.scan_file(path, "oversized")
            finally:
                CHECKER.MAX_FILE_BYTES = original
        self.assertEqual(scanner.report()["status"], "incomplete")

    def test_nested_archives_share_one_global_budget(self):
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("payload.txt", b"x" * 1_000)
        scanner = CHECKER.Scanner()
        original = CHECKER.MAX_SCAN_BYTES
        try:
            CHECKER.MAX_SCAN_BYTES = len(output.getvalue()) + 100
            scanner.scan_bytes("candidate.whl", output.getvalue())
        finally:
            CHECKER.MAX_SCAN_BYTES = original
        self.assertEqual(scanner.report()["status"], "incomplete")
        self.assertTrue(scanner.limit_reached)
        self.assertEqual(scanner.report()["errors"][0]["category"], "scan_size_limit")


if __name__ == "__main__":
    unittest.main()
