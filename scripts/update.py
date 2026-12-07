#!/usr/bin/env python3
"""Bump each package to its app's latest GitHub release.

For every package below, read the app's latest release, find the installer
asset and its hash in the release's SHA256SUMS.txt, then rewrite the
package's <version>, <releaseNotes>, download URL and checksum. Packages
that are already current are left untouched.

Environment: GITHUB_TOKEN (optional, raises the GitHub API rate limit).
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent / "packages"
PACKAGES = {
    "priomode": {"repo": "Eabusham2/PrioMode", "asset": "PrioMode-{version}-windows-x64.exe"},
    "drivetempmon": {"repo": "Eabusham2/DriveTempMon", "asset": "DriveTempMon-{version}-windows-x64-setup.exe"},
    "maxpriogames": {"repo": "Eabusham2/MaxPrioGames", "asset": "MaxPrioGames-{version}-windows-x64-setup.exe"},
}


def get(url: str) -> bytes:
    headers = {"User-Agent": "eabusham2-chocolatey-updater", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as response:
        return response.read()


def latest_release(repo: str) -> dict:
    return json.loads(get(f"https://api.github.com/repos/{repo}/releases/latest"))


def read(path: pathlib.Path) -> str:
    return path.read_bytes().decode("utf-8")


def write(path: pathlib.Path, text: str) -> None:
    path.write_bytes(text.encode("utf-8"))


def update(package: str, cfg: dict, release: dict, sums: str) -> bool:
    folder = ROOT / package
    nuspec_path = folder / f"{package}.nuspec"
    install_path = folder / "tools" / "chocolateyinstall.ps1"
    nuspec = read(nuspec_path)
    current = re.search(r"<version>([^<]+)</version>", nuspec).group(1)
    version = release["tag_name"].lstrip("v")
    if version == current:
        print(f"{package}: {current} is current")
        return False

    asset_name = cfg["asset"].format(version=version)
    asset = next((a for a in release.get("assets", []) if a["name"] == asset_name), None)
    if asset is None:
        print(f"{package}: release {release['tag_name']} has no {asset_name}; skipping", file=sys.stderr)
        return False
    match = re.search(rf"^([0-9a-fA-F]{{64}})\s+\*?{re.escape(asset_name)}\s*$", sums, re.M)
    if match is None:
        print(f"{package}: no hash for {asset_name} in SHA256SUMS.txt; skipping", file=sys.stderr)
        return False
    sha256 = match.group(1).lower()

    nuspec = nuspec.replace(f"<version>{current}</version>", f"<version>{version}</version>", 1)
    nuspec = re.sub(r"(<releaseNotes>[^<]*/releases/tag/v)[^<]+(</releaseNotes>)", rf"\g<1>{version}\g<2>", nuspec)
    install = read(install_path)
    install, urls = re.subn(
        r"https://github\.com/[^'\"]+/releases/download/[^'\"]+",
        asset["browser_download_url"],
        install,
    )
    install, sums_replaced = re.subn(r"((?:C|c)hecksum64\s*=\s*')[0-9a-fA-F]{64}(')", rf"\g<1>{sha256}\g<2>", install)
    if urls != 1 or sums_replaced != 1:
        raise RuntimeError(f"{package}: expected one URL and one checksum in chocolateyinstall.ps1")
    write(nuspec_path, nuspec)
    write(install_path, install)
    print(f"{package}: {current} -> {version}")
    return True


def main() -> int:
    changed = False
    for package, cfg in PACKAGES.items():
        try:
            release = latest_release(cfg["repo"])
            sums_url = f"https://github.com/{cfg['repo']}/releases/download/{release['tag_name']}/SHA256SUMS.txt"
            sums = get(sums_url).decode("utf-8", "replace")
        except Exception as error:  # one failing app shouldn't block the others
            print(f"{package}: {error}", file=sys.stderr)
            continue
        changed |= update(package, cfg, release, sums)
    print("updated" if changed else "no updates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
