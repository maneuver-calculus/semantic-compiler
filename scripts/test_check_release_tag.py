"""Release gates reject mismatched tags, mixed artifacts, and ambiguous metadata."""
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile

from check_release_tag import check_release


class ReleaseIdentityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.project = self.root / "pyproject.toml"
        self.project.write_text('[project]\nname = "maneuver-calculus"\nversion = "0.1.0a2"\n')
        self.dist = self.root / "dist"
        self.dist.mkdir()
        self.write_artifacts()

    def write_artifacts(self, wheel_version="0.1.0a2", sdist_version="0.1.0a2", name="maneuver-calculus"):
        with zipfile.ZipFile(self.dist / "package.whl", "w") as wheel:
            wheel.writestr("package.dist-info/METADATA", f"Name: {name}\nVersion: {wheel_version}\n")
        content = f"Name: {name}\nVersion: {sdist_version}\n".encode()
        with tarfile.open(self.dist / "package.tar.gz", "w:gz") as sdist:
            member = tarfile.TarInfo("package/PKG-INFO")
            member.size = len(content)
            sdist.addfile(member, io.BytesIO(content))

    def test_runtime_dependencies_and_extras_are_rejected(self):
        for header in ("Requires-Dist: synthetic", "Provides-Extra: synthetic"):
            for target in ("wheel_version", "sdist_version"):
                with self.subTest(header=header, target=target):
                    self.write_artifacts(**{target: "0.1.0a2\n" + header})
                    with self.assertRaisesRegex(ValueError, "zero dependencies"):
                        check_release(self.project, self.dist)

    def test_dynamic_or_declared_requirements_are_rejected(self):
        original = self.project.read_text()
        for setting in ('dependencies=["synthetic"]', 'dynamic=["dependencies"]',
                        '[project.optional-dependencies]\ntest=["synthetic"]'):
            self.project.write_text(original + setting)
            with self.assertRaisesRegex(ValueError, "statically empty"):
                check_release(self.project, self.dist)

    def test_matching_release_and_ordinary_ci_pass(self):
        self.assertEqual(check_release(self.project, self.dist, "v0.1.0a2"), ("maneuver-calculus", "0.1.0a2"))
        self.assertEqual(check_release(self.project, self.dist), ("maneuver-calculus", "0.1.0a2"))

    def test_wrong_release_tag_is_rejected(self):
        for tag in ("0.1.0a2", "v0.1.0a1", "refs/tags/v0.1.0a2"):
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, "Release tag"):
                check_release(self.project, self.dist, tag)

    def test_mixed_wheel_or_sdist_version_is_rejected(self):
        for versions in (("0.1.0a1", "0.1.0a2"), ("0.1.0a2", "0.1.0a1")):
            self.write_artifacts(*versions)
            with self.subTest(versions=versions), self.assertRaisesRegex(ValueError, "identity differs"):
                check_release(self.project, self.dist, "v0.1.0a2")

    def test_another_project_is_rejected(self):
        self.write_artifacts(name="another-project")
        with self.assertRaisesRegex(ValueError, "identity differs"):
            check_release(self.project, self.dist)

    def test_extra_release_file_is_rejected(self):
        (self.dist / "private-log.txt").write_text("not a distribution")
        with self.assertRaisesRegex(ValueError, "exactly one wheel"):
            check_release(self.project, self.dist)

    def test_ambiguous_wheel_identity_is_rejected(self):
        with zipfile.ZipFile(self.dist / "package.whl", "a") as wheel:
            wheel.writestr("other.dist-info/METADATA", "Name: other\nVersion: 0.1.0a2\n")
        with self.assertRaisesRegex(ValueError, "one top-level"):
            check_release(self.project, self.dist)


if __name__ == "__main__":
    unittest.main()
