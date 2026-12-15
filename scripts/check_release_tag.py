"""Require matching project, built-distribution, and optional release-tag identities."""
from __future__ import annotations

import argparse
from email.parser import BytesParser
from pathlib import Path
import re
import tarfile
import tomllib
import zipfile


def normalized(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def distribution_identity(path: Path) -> tuple[str, str]:
    if path.suffix == ".whl":
        with zipfile.ZipFile(path) as archive:
            members = [
                name for name in archive.namelist()
                if len(Path(name).parts) == 2 and name.endswith(".dist-info/METADATA")
            ]
            if len(members) != 1:
                raise ValueError("Wheel must have one top-level distribution METADATA file")
            content = archive.read(members[0])
    elif path.name.endswith(".tar.gz"):
        with tarfile.open(path, "r:gz") as archive:
            members = [
                member for member in archive.getmembers()
                if member.isfile() and len(Path(member.name).parts) == 2
                and member.name.endswith("/PKG-INFO")
            ]
            if len(members) != 1:
                raise ValueError("Sdist must have one top-level PKG-INFO file")
            stream = archive.extractfile(members[0])
            if stream is None:
                raise ValueError("Sdist metadata is unreadable")
            with stream:
                content = stream.read()
    else:
        raise ValueError("Only a wheel and a .tar.gz source distribution may be released")
    metadata = BytesParser().parsebytes(content, headersonly=True)
    if len(metadata.get_all("Name", [])) != 1 or len(metadata.get_all("Version", [])) != 1:
        raise ValueError("Distribution metadata must contain exactly one Name and Version")
    if "Requires-Dist" in metadata or "Provides-Extra" in metadata:
        raise ValueError("Public distributions must declare zero dependencies and zero extras")
    return normalized(metadata["Name"]), metadata["Version"]


def check_release(project: Path, directory: Path, tag: str = "") -> tuple[str, str]:
    with project.open("rb") as stream:
        settings = tomllib.load(stream)["project"]
    if settings.get("dependencies") or settings.get("optional-dependencies") or (
            {"dependencies", "optional-dependencies"} & set(settings.get("dynamic", []))):
        raise ValueError("Public dependencies and extras must be statically empty")
    name, version = normalized(settings["name"]), settings["version"]
    if tag and tag != "v" + version:
        raise ValueError("Release tag must equal v plus the pyproject.toml version")
    artifacts = list(directory.iterdir())
    if (
        len(artifacts) != 2
        or not all(path.is_file() for path in artifacts)
        or sum(path.suffix == ".whl" for path in artifacts) != 1
        or sum(path.name.endswith(".tar.gz") for path in artifacts) != 1
    ):
        raise ValueError("Release directory must contain exactly one wheel and one .tar.gz sdist")
    for path in artifacts:
        if distribution_identity(path) != (name, version):
            raise ValueError("Built distribution identity differs from pyproject.toml")
    return name, version


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path("pyproject.toml"))
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    parser.add_argument("--tag", default="", help="Release tag; omit for ordinary CI builds")
    args = parser.parse_args()
    try:
        name, version = check_release(args.project, args.dist, args.tag)
    except (KeyError, OSError, ValueError, tarfile.TarError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Release identity check failed: {error}\n")
    print(f"Release identity verified: {name}=={version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
