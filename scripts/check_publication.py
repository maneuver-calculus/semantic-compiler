"""Scan publication files and archive members without printing matched content.

Usage: python scripts/check_publication.py [PATH ...]
With no paths, scan the repository containing this script. Archives are inspected
in memory, never extracted. Exit codes: 0 clean, 1 findings, 2 incomplete scan.
This bounded heuristic is a release check, not proof that all data is public.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile
import zipfile


EXCLUDED_DIRECTORIES = frozenset({
    ".git", ".hg", ".svn", ".venv", "venv", "env", ".env.local", ".tox",
    ".nox", "node_modules", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", "build", ".eggs",
})
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
MAX_ARCHIVE_MEMBERS = 20_000
MAX_ARCHIVE_DEPTH = 3
MAX_SCAN_BYTES = 768 * 1024 * 1024
MAX_SCAN_FILES = 100_000
ARCHIVE_SUFFIXES = (".whl", ".zip", ".tar.gz", ".tgz", ".tar", ".tar.bz2", ".tar.xz")

# Keep examples portable. An arbitrary real-looking account is not a placeholder.
PLACEHOLDERS = frozenset({
    "user", "username", "your-user", "your-username", "example-user",
    "placeholder", "redacted", "name", "your-name", "public", "default",
    "all users",
})
HOME = re.compile(
    r"(?i)(?:(?<![a-z])(?:[a-z]:)?[\\/]+users[\\/]+|"
    r"(?<![a-z])[\\/]+home[\\/]+)"
    r"(?P<account><[^>\r\n]+>|\{[^}\r\n]+\}|\[[^\]\r\n]+\]|"
    r"\$\{[^}\r\n]+\}|%[^%\r\n]+%|[^\\/\s\"'<>:;,)\]}]+)"
)
CLOUD = re.compile(
    r"(?i)(?:[\\/](?:iCloud" + r"Drive|iCloud Drive|One" + r"Drive"
    r"(?: - [^\\/\r\n\"<>]+)?|Dropbox|Google Drive)[\\/])"
)
FILE_URL = re.compile(r"(?i)\bfile:[\\/]{1,3}[^\s\"'<>]+")
CREDENTIALS = (
    re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bsk-(?:(?:proj|svcacct)-[A-Za-z0-9_-]{16,}|[A-Za-z0-9]{32,})\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b"),
    re.compile(r"(?i)https?://[^/\s:@]+:[^/\s@]{8,}@[^/\s]+"),
)
SECRET_FILE = re.compile(
    r"(?i)^(?:\.env(?:\.(?!example$|sample$|template$)[^.]+)?|"
    r"\.(?:netrc|pypirc|npmrc|git-credentials)|auth\.json|credentials(?:\.[^.]+)?|"
    r"id_(?:rsa|dsa|ecdsa|ed25519)|"
    r".+\.(?:pem|p12|pfx|key))$"
)
PRIVATE_INVENTORY_FILE = re.compile(
    r"(?i)^(?:(?:personal|private|local|workspace)[_-]"
    r"(?:repo(?:sitory|sitories)?|repositories|workspace|filesystem|file|path)"
    r"[_-](?:inventory|catalog|listing)|"
    r"(?:repo(?:sitory|sitories)?|repositories|workspace)[_-]"
    r"(?:inventory|catalog)[_-](?:private|personal))\.(?:jsonl?|csv|tsv|txt|md)$"
)
INVENTORY_ROOT = re.compile(
    r"""(?ix)["'](?:discovery_roots|local_roots|repository_root|workspace_root|"""
    r"""checkout_root)["']\s*:\s*(?:\[\s*)?["']"""
    r"""(?P<path>(?:[a-z]:[\\/]|/(?!/))[^"'\r\n]*)["']"""
)


def placeholder(account: str) -> bool:
    """Accept explicit template syntax and a small set of generic examples."""
    value = account.casefold()
    return (
        value in PLACEHOLDERS
        or (value.startswith(("<", "{", "[", "${", "%"))
            and value.endswith((">", "}", "]", "%")))
    )


def findings(text: str, *, filename: bool = False) -> list[tuple[str, int, int]]:
    """Return categories and spans, never the sensitive matched values."""
    matches = []
    for match in HOME.finditer(text):
        if not placeholder(match.group("account")):
            matches.append(("personal_home_path", *match.span()))
    for category, pattern in (
        ("personal_cloud_path", CLOUD), ("local_file_url", FILE_URL),
    ):
        for match in pattern.finditer(text):
            # Explicit file-URL templates are documentation, not captured paths.
            if category == "local_file_url" and (
                "<" in match.group() or match.group().casefold().startswith("file:///path/to/")
            ):
                continue
            matches.append((category, *match.span()))
    for pattern in CREDENTIALS:
        matches.extend(("credential", *match.span()) for match in pattern.finditer(text))
    for match in INVENTORY_ROOT.finditer(text):
        value = match.group("path")
        home = HOME.search(value)
        if (re.search(r"<[^>]+>|\$\{[^}]+\}|%[^%]+%", value)
                or value.startswith("/path/to/")
                or (home and placeholder(home.group("account")))):
            continue
        matches.append(("local_inventory_path", *match.span("path")))
    if filename:
        normalized = text.replace("\\", "/")
        for component in re.finditer(r"[^/!]+", normalized):
            part = component.group()
            for category, pattern in (
                ("credential_filename", SECRET_FILE),
                ("private_inventory_filename", PRIVATE_INVENTORY_FILE),
            ):
                if pattern.fullmatch(part):
                    matches.append((category, *component.span()))
    return matches


def safe_label(label: str) -> str:
    """File names can themselves contain secrets; redact those spans too."""
    spans = sorted((start, end) for _, start, end in findings(label, filename=True))
    if not spans:
        return label
    merged = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    for start, end in reversed(merged):
        label = label[:start] + "<redacted>" + label[end:]
    return label


def texts(data: bytes):
    """Scan SQLite/opaque bytes as well as ordinary UTF-8/UTF-16 files."""
    yield data.decode("utf-8", errors="replace")
    if b"\x00" in data:
        for encoding in ("utf-16-le", "utf-16-be"):
            yield data.decode(encoding, errors="replace")


# The Enterprise 20.1 source quotes path examples. Reconcile only the 18
# reviewed locations in the immutable catalog, including its exact encoding.
# No account names, directories or other assets are exempt from detection.
CATALOG_SHA256 = "504e76e031210c2265c0cd95e231d19df0dd37f73421497784e801fe36f467ca"
PATH_SPANS_SHA256 = "f5acb3d2a439482de954f6432cec3c36cd7b996d280f1590eb1e79b375da6199"


def reviewed_catalog(label, data, spans):
    name = label.rsplit("!", 1)[-1]
    expected = "mc_atlas/data/r4/catalog.json"
    return ((name == expected or name.endswith("/"+expected))
            and len(spans)==18 and all(k=="personal_home_path" for k,_,_ in spans)
            and sha256(data).hexdigest()==CATALOG_SHA256
            and sha256(json.dumps(spans).encode()).hexdigest()==PATH_SPANS_SHA256)


class Scanner:
    def __init__(self):
        self.catalog_examples = {}
        self.scanned_files = 0
        self.scanned_bytes = 0
        self.limit_reached = False
        self.issues: set[tuple[str, str]] = set()
        self.errors: set[tuple[str, str]] = set()

    def issue(self, label: str, category: str, *, error: bool = False):
        (self.errors if error else self.issues).add((safe_label(label), category))

    def scan_bytes(self, label: str, data: bytes, *, depth: int = 0):
        if (self.scanned_files >= MAX_SCAN_FILES
                or self.scanned_bytes + len(data) > MAX_SCAN_BYTES):
            self.limit_reached = True
            self.issue(label, "scan_size_limit", error=True)
            return
        self.scanned_files += 1
        self.scanned_bytes += len(data)
        for category, _, _ in findings(label, filename=True):
            self.issue(label, category)
        for text in texts(data):
            spans = findings(text)
            if reviewed_catalog(label, data, spans):
                self.catalog_examples[safe_label(label)] = len(spans)
                continue
            for category, _, _ in spans:
                self.issue(label, category)
        if (label.lower().endswith(ARCHIVE_SUFFIXES) or data.startswith((b"PK\x03\x04", b"\x1f\x8b"))
                or data[257:262] == b"ustar"):
            if depth >= MAX_ARCHIVE_DEPTH:
                self.issue(label, "archive_depth_limit", error=True)
            else:
                self.scan_archive(label, data, depth=depth + 1)

    def member_allowed(self, name: str, label: str, *, linked: bool) -> bool:
        for category, _, _ in findings(name, filename=True):
            self.issue(label, category)
        normalized = name.replace("\\", "/")
        if (PurePosixPath(normalized).is_absolute() or ".." in normalized.split("/")
                or re.match(r"^[A-Za-z]:", normalized)):
            self.issue(label, "unsafe_archive_path")
        if linked:
            self.issue(label, "linked_archive_member")
            return False
        return True

    def scan_archive(self, label: str, data: bytes, *, depth: int):
        total = 0
        count = 0
        seen = set()

        def budget(size: int, member_label: str) -> bool:
            nonlocal total, count
            if member_label.casefold() in seen:
                self.issue(member_label, "duplicate_member", error=True)
                return False
            seen.add(member_label.casefold())
            total += size
            count += 1
            if (size > MAX_FILE_BYTES or total > MAX_ARCHIVE_BYTES
                    or count > MAX_ARCHIVE_MEMBERS):
                self.issue(member_label, "archive_size_limit", error=True)
                return False
            return True

        try:
            if label.lower().endswith((".whl", ".zip")) or data.startswith(b"PK\x03\x04"):
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    for member in archive.infolist():
                        if self.limit_reached:
                            break
                        member_label = label + "!" + member.filename
                        if member.flag_bits & 1 or member.orig_filename != member.filename:
                            self.issue(member_label, "unsafe_archive_member", error=True)
                            continue
                        linked = stat.S_ISLNK(member.external_attr >> 16)
                        if not self.member_allowed(member.filename, member_label, linked=linked):
                            continue
                        if member.is_dir():
                            continue
                        if not budget(member.file_size, member_label):
                            break
                        self.scan_bytes(member_label, archive.read(member), depth=depth)
            else:
                with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as archive:
                    for member in archive:
                        if self.limit_reached:
                            break
                        member_label = label + "!" + member.name
                        if not self.member_allowed(
                            member.name, member_label, linked=member.issym() or member.islnk()
                        ):
                            continue
                        if member.isdir():
                            continue
                        if not member.isfile():
                            self.issue(member_label, "special_archive_member")
                            continue
                        if not budget(member.size, member_label):
                            break
                        stream = archive.extractfile(member)
                        if stream is None:
                            self.issue(member_label, "unreadable_archive_member", error=True)
                        else:
                            self.scan_bytes(member_label, stream.read(), depth=depth)
        except (OSError, ValueError, RuntimeError, EOFError,
                tarfile.TarError, zipfile.BadZipFile):
            self.issue(label, "unreadable_archive", error=True)

    def scan_file(self, path: Path, label: str):
        if self.limit_reached:
            return
        if path.is_symlink():
            self.issue(label, "linked_file")
            return
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                self.issue(label, "file_size_limit", error=True)
                return
            self.scan_bytes(label, path.read_bytes())
        except OSError:
            self.issue(label, "unreadable_file", error=True)

    def scan_path(self, path: Path):
        # Never include the caller's absolute filesystem location in reports.
        if path.is_symlink():
            self.issue(path.name, "linked_input")
        elif path.is_file():
            self.scan_file(path, path.name)
        elif path.is_dir():
            def walk_error(_error):
                self.issue(".", "unreadable_directory", error=True)

            for directory, dirs, files in os.walk(path, followlinks=False, onerror=walk_error):
                if self.limit_reached:
                    return
                current = Path(directory)
                for name in list(dirs):
                    child = current / name
                    label = child.relative_to(path).as_posix()
                    if child.is_symlink():
                        self.issue(label, "linked_directory")
                        dirs.remove(name)
                    elif name in EXCLUDED_DIRECTORIES:
                        dirs.remove(name)
                for name in sorted(files):
                    child = current / name
                    self.scan_file(child, child.relative_to(path).as_posix())
        else:
            self.issue(path.name, "missing_input", error=True)

    def report(self):
        return {
            "status": "incomplete" if self.errors else "findings" if self.issues else "clean",
            "scanned_files": self.scanned_files,
            "reviewed_public_catalog_path_examples": self.catalog_examples,
            "scanned_bytes": self.scanned_bytes,
            "issues": [{"path": path, "category": category}
                       for path, category in sorted(self.issues)],
            "errors": [{"path": path, "category": category}
                       for path, category in sorted(self.errors)],
        }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path, help="Source directory or release archive")
    args = parser.parse_args(argv)
    scanner = Scanner()
    for path in args.paths or [Path(__file__).resolve().parents[1]]:
        scanner.scan_path(path)
    print(json.dumps(scanner.report(), indent=2, ensure_ascii=True))
    return 2 if scanner.errors else 1 if scanner.issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
