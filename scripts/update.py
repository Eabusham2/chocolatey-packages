#!/usr/bin/env python3
"""Bump each package to its app's latest GitHub release.

For every package below, read the app's latest release, find the download
asset and its SHA-256 (GitHub's own asset digest, or the release's
SHA256SUMS.txt for older assets that have none), then rewrite the package's
<version>, <releaseNotes>, download URL and checksum. Packages that are
already current are left untouched.

A package marked "split" may be published as one file or, above GitHub's 2 GB
limit, as <asset>.part000, .part001, ... described by <asset>.parts.json. Its
install script joins the parts listed in its RELEASE FILES block.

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
    "tempmountain": {"repo": "Eabusham2/TempMountain", "asset": "TempMountain-{version}-windows-x64-setup.exe"},
    "maxpriogames": {"repo": "Eabusham2/MaxPrioGames", "asset": "MaxPrioGames-{version}-windows-x64-setup.exe"},
    "gamemode": {"repo": "Eabusham2/game-mode", "asset": "GameMode.exe"},
    "cmd-spy": {"repo": "Eabusham2/CMD-spy", "asset": "CmdSpy-{version}-win-x64.zip"},
    "mangum-si": {"repo": "Eabusham2/Mangum-SI", "asset": "Mangum.SI-{version}-Windows-x64.exe"},
    "new-file-spy": {"repo": "Eabusham2/New-File-spy", "asset": "FileSpy-{version}-windows-x64.zip"},
    "task-prio-memory": {"repo": "Eabusham2/task-prio-memory", "asset": "TaskPrioMemory.exe"},
    "whats-making-my-mouse-spin": {"repo": "Eabusham2/whats-making-my-mouse-spin", "asset": "mouse_spin.exe"},
    "smart-ai-studio": {"repo": "Eabusham2/smart-ai-studio", "asset": "SmartAI-Windows-x86_64-portable.zip", "split": True},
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


def asset_sha256(asset: dict, asset_name: str, sums: str | None) -> str | None:
    digest = asset.get("digest") or ""
    if re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
        return digest[7:].lower()
    if sums:
        match = re.search(rf"^([0-9a-fA-F]{{64}})\s+\*?{re.escape(asset_name)}\s*$", sums, re.M)
        if match:
            return match.group(1).lower()
    return None


def set_version(nuspec: str, current: str, version: str) -> str:
    nuspec = nuspec.replace(f"<version>{current}</version>", f"<version>{version}</version>", 1)
    return re.sub(r"(<releaseNotes>[^<]*/releases/tag/v)[^<]+(</releaseNotes>)", rf"\g<1>{version}\g<2>", nuspec)


def release_files(release: dict, asset_name: str, sums: str | None) -> tuple[str, list[tuple[str, str]]] | None:
    """The archive's SHA-256 and the (url, SHA-256) of each file that makes it up."""
    assets = {a["name"]: a for a in release.get("assets", [])}
    if asset_name in assets:
        sha256 = asset_sha256(assets[asset_name], asset_name, sums)
        return (sha256, [(assets[asset_name]["browser_download_url"], sha256)]) if sha256 else None
    listing = assets.get(f"{asset_name}.parts.json")
    if listing is None:
        return None
    manifest = json.loads(get(listing["browser_download_url"]))
    names = [part["name"] for part in manifest["parts"]]
    published = sorted(n for n in assets if re.fullmatch(re.escape(asset_name) + r"\.part\d+", n))
    if manifest["archive"] != asset_name or not names or names != published:
        raise RuntimeError(f"{listing['name']} does not match the published parts")
    files = []
    for part in manifest["parts"]:
        sha256 = part["sha256"].lower()
        if asset_sha256(assets[part["name"]], part["name"], sums) not in (None, sha256):
            raise RuntimeError(f"{part['name']} does not match the hash in {listing['name']}")
        files.append((assets[part["name"]]["browser_download_url"], sha256))
    archive = manifest["sha256"].lower()
    for sha256 in [archive] + [f[1] for f in files]:
        if not re.fullmatch(r"[0-9a-f]{64}", sha256):
            raise RuntimeError(f"{listing['name']} has a malformed hash")
    return archive, files


def write_release_files(package: str, install: str, archive: str, files: list[tuple[str, str]]) -> str:
    lines = ["# BEGIN RELEASE FILES", f"$archiveSha256 = '{archive}'", "$parts = @("]
    lines += [f"  @{{ Url = '{url}'; Sha256 = '{sha256}' }}" for url, sha256 in files]
    lines += [")", "# END RELEASE FILES"]
    newline = "\r\n" if "\r\n" in install else "\n"  # Windows checkouts use CRLF
    pattern = r"# BEGIN RELEASE FILES\r?\n.*?# END RELEASE FILES"
    install, count = re.subn(pattern, lambda _: newline.join(lines), install, flags=re.S)
    if count != 1:
        raise RuntimeError(f"{package}: expected one RELEASE FILES block in chocolateyinstall.ps1")
    return install


def update(package: str, cfg: dict, release: dict, sums: str | None) -> bool:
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
    if cfg.get("split"):
        found = release_files(release, asset_name, sums)
        if found is None:
            print(f"{package}: release {release['tag_name']} has no usable {asset_name}; skipping", file=sys.stderr)
            return False
        install = write_release_files(package, read(install_path), *found)
        write(nuspec_path, set_version(nuspec, current, version))
        write(install_path, install)
        print(f"{package}: {current} -> {version} ({len(found[1])} file(s))")
        return True

    asset = next((a for a in release.get("assets", []) if a["name"] == asset_name), None)
    if asset is None:
        print(f"{package}: release {release['tag_name']} has no {asset_name}; skipping", file=sys.stderr)
        return False
    sha256 = asset_sha256(asset, asset_name, sums)
    if sha256 is None:
        print(f"{package}: no SHA-256 for {asset_name} (no asset digest or SHA256SUMS.txt entry); skipping", file=sys.stderr)
        return False

    nuspec = set_version(nuspec, current, version)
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
        except Exception as error:  # one failing app shouldn't block the others
            print(f"{package}: {error}", file=sys.stderr)
            continue
        sums = None
        if not all(re.fullmatch(r"sha256:[0-9a-fA-F]{64}", a.get("digest") or "") for a in release.get("assets", [])):
            try:
                sums_url = f"https://github.com/{cfg['repo']}/releases/download/{release['tag_name']}/SHA256SUMS.txt"
                sums = get(sums_url).decode("utf-8", "replace")
            except Exception as error:
                print(f"{package}: no SHA256SUMS.txt ({error})", file=sys.stderr)
        try:
            changed |= update(package, cfg, release, sums)
        except Exception as error:
            print(f"{package}: {error}", file=sys.stderr)
    print("updated" if changed else "no updates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
