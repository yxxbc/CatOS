#!/usr/bin/env python3
"""Create/update a local aarch64 repository from CatOS architecture-independent packages.

CatOS' upstream repository only publishes x86_64 builds today. Packages whose
PKGBUILD declares ``arch=('any')`` are architecture-independent, so they can be
served from an aarch64 repository unchanged. This helper mirrors those packages
and rebuilds ``catos.db`` with repo-add. Architecture-specific CatOS packages
still need to be built on Arch Linux ARM (see docs/arm64.md).
"""

from __future__ import annotations

import argparse
import gzip
import io
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

DEFAULT_UPSTREAM = "https://pkgs.catos.info/x86_64"
REPO_NAME = "catos"


def fetch(url: str, timeout: int = 60) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "catos-arm64-repo/1"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def parse_database(data: bytes) -> list[dict[str, str]]:
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    packages: list[dict[str, str]] = []
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for member in archive.getmembers():
            if not member.name.endswith("/desc"):
                continue
            lines = archive.extractfile(member).read().decode("utf-8", "replace").splitlines()
            fields: dict[str, str] = {}
            index = 0
            while index < len(lines):
                key = lines[index]
                if not key.startswith("%") or index + 1 >= len(lines):
                    index += 1
                    continue
                values: list[str] = []
                index += 1
                while index < len(lines) and not lines[index].startswith("%"):
                    values.append(lines[index])
                    index += 1
                fields[key] = "\n".join(values).strip()
            packages.append(fields)
    return packages


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", default=DEFAULT_UPSTREAM,
                        help="CatOS x86_64 repository base URL")
    parser.add_argument("--output", type=Path, default=Path("repo/aarch64"),
                        help="local aarch64 repository directory")
    parser.add_argument("--name", default=REPO_NAME, help="pacman repository name")
    parser.add_argument("--no-packages", action="store_true",
                        help="do not download packages; only rebuild the database")
    args = parser.parse_args()

    repo = args.output
    repo.mkdir(parents=True, exist_ok=True)

    if args.no_packages:
        packages: list[dict[str, str]] = []
    else:
        database_url = f"{args.upstream.rstrip('/')}/{args.name}.db"
        packages = parse_database(fetch(database_url))
        packages = [pkg for pkg in packages if pkg.get("%ARCH%") == "any"]
        if not packages:
            print("error: no arch=any packages found in upstream database", file=sys.stderr)
            return 1

    if not args.no_packages:
        for index, pkg in enumerate(packages, 1):
            filename = pkg["%FILENAME%"]
            destination = repo / filename
            if destination.exists() and destination.stat().st_size == int(pkg.get("%CSIZE%", "0")):
                continue
            print(f"[{index}/{len(packages)}] {filename}")
            data = fetch(f"{args.upstream.rstrip('/')}/{filename}")
            with tempfile.NamedTemporaryFile(dir=repo, prefix=".download-", delete=False) as tmp:
                tmp.write(data)
                tmp_path = Path(tmp.name)
            tmp_path.replace(destination)

    package_files = sorted(str(path) for path in repo.glob("*.pkg.tar.*"))
    if not package_files:
        print("error: no packages found in output repository", file=sys.stderr)
        return 1

    db = repo / f"{args.name}.db.tar.gz"
    subprocess.run(["repo-add", "--quiet", "--remove", str(db), *package_files], check=True)

    # GitHub Pages does not follow symlinks; keep ``catos.db`` as a real copy.
    public_db = repo / f"{args.name}.db"
    if public_db.is_symlink() or public_db.exists():
        public_db.unlink()
    shutil.copyfile(db, public_db)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
