#!/usr/bin/env python3
"""Submit new app releases to winget, with at most one open pull request per app.

For every app below, compare its latest GitHub release with the version in
microsoft/winget-pkgs and with the app's own pull requests there:

- already in winget, or already waiting in an open pull request: nothing to do
- an older version is waiting: close that pull request and open one for the new
  version, which keeps the manifest changes made in the old one
- a moderator has approved the older version: leave it to merge, then submit
  the new version on the next run
- this version's pull request was closed without merging: leave it alone,
  unless --resubmit is given
- a download the manifest needs is not in the release (for example, it was
  published in parts): skip, because winget installs single files only

The new manifest is the previous one with its version, links, SHA-256 hashes
and release date updated.

Environment:
  WINGET_TOKEN  classic token with the public_repo scope. Without it, the
                script only reports what it would do.
  GITHUB_TOKEN  optional, used for reading when WINGET_TOKEN is not set.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
UPSTREAM = "microsoft/winget-pkgs"
OWNER = "Eabusham2"
FORK = f"{OWNER}/winget-pkgs"
AUTHOR = {"name": OWNER, "email": "50059804+Eabusham2@users.noreply.github.com"}
APPROVED = "Moderator-Approved"

# winget package: GitHub repository with its releases
APPS = {
    "Eabusham2.PrioMode": "Eabusham2/PrioMode",
    "Eabusham2.DriveTempMon": "Eabusham2/DriveTempMon",
    "Eabusham2.TempMountain": "Eabusham2/TempMountain",
    "Eabusham2.MaxPrioGames": "Eabusham2/MaxPrioGames",
    "Eabusham2.GameMode": "Eabusham2/game-mode",
    "Eabusham2.CMDspy": "Eabusham2/CMD-spy",
    "Eabusham2.MangumSI": "Eabusham2/Mangum-SI",
    "Eabusham2.FileSpy": "Eabusham2/New-File-spy",
    "Eabusham2.TaskPriorityMemory": "Eabusham2/task-prio-memory",
    "Eabusham2.WhatsMakingMyMouseSpin": "Eabusham2/whats-making-my-mouse-spin",
    "Eabusham2.SmartAIStudio": "Eabusham2/smart-ai-studio",
}
# Added to the next version of a manifest that has no privacy policy link yet.
PRIVACY = {
    "Eabusham2.SmartAIStudio": "https://github.com/Eabusham2/smart-ai-studio/blob/master/PRIVACY.md",
}


class ApiError(RuntimeError):
    def __init__(self, status: int, message: str):
        super().__init__(f"GitHub answered {status}: {message}")
        self.status = status


class Skip(Exception):
    """This app has nothing to submit; the message says why."""


class GitHub:
    def __init__(self, token: str = ""):
        self.token = token

    def request(self, method: str, path: str, body: dict | None = None, raw: bool = False):
        headers = {"User-Agent": "eabusham2-winget-updater", "X-GitHub-Api-Version": "2022-11-28",
                   "Accept": "application/vnd.github.raw+json" if raw else "application/vnd.github+json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(API + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                text = response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            try:
                message = json.loads(error.read()).get("message", "")
            except ValueError:
                message = error.reason
            raise ApiError(error.code, message) from None
        return text if raw else json.loads(text or "null")

    def get(self, path: str, raw: bool = False):
        return self.request("GET", path, raw=raw)

    def find(self, path: str, raw: bool = False):
        """Like get, but None when it does not exist."""
        try:
            return self.get(path, raw)
        except ApiError as error:
            if error.status == 404:
                return None
            raise


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", version))


def package_folder(package: str) -> str:
    publisher, name = package.split(".", 1)
    return f"manifests/{publisher[0].lower()}/{publisher}/{name}"


# --- what winget has, and what is waiting ------------------------------------

def merged_version(github: GitHub, package: str) -> str | None:
    """The newest version of the package in winget, or None."""
    entries = github.find(f"/repos/{UPSTREAM}/contents/{package_folder(package)}?ref=master") or []
    versions = [entry["name"] for entry in entries if entry["type"] == "dir" and entry["name"][:1].isdigit()]
    return max(versions, key=version_key, default=None)


def submitted_version(github: GitHub, package: str, number: int) -> str | None:
    """The version of this package that a pull request adds, or None."""
    prefix = package_folder(package) + "/"
    for file in github.get(f"/repos/{UPSTREAM}/pulls/{number}/files?per_page=100"):
        if file["status"] != "removed" and file["filename"].startswith(prefix):
            return file["filename"][len(prefix):].split("/")[0]
    return None


def pull_requests(github: GitHub, package: str, listed: list[int]) -> list[dict]:
    """Every pull request of ours for the package, in any state.

    They are found through the fork's branches, which are always up to date,
    and through search, which also covers branches that no longer exist.
    """
    numbers = set(listed)
    prefix = urllib.parse.quote(f"heads/{package}-")
    for ref in github.get(f"/repos/{FORK}/git/matching-refs/{prefix}"):
        head = urllib.parse.quote(f"{OWNER}:{ref['ref'].removeprefix('refs/heads/')}")
        numbers.update(pr["number"] for pr in github.get(f"/repos/{UPSTREAM}/pulls?state=all&head={head}"))
    found = []
    for number in sorted(numbers):
        version = submitted_version(github, package, number)
        if version:
            found.append({**github.get(f"/repos/{UPSTREAM}/pulls/{number}"), "version": version})
    return found


def search(github: GitHub, query: str) -> list[dict]:
    query = urllib.parse.quote(f"repo:{UPSTREAM} is:pr {query}")
    return github.get(f"/search/issues?per_page=100&q={query}")["items"]


def title_has(package: str, title: str) -> bool:
    return re.search(rf"(?<![\w.]){re.escape(package)}(?![\w.])", title) is not None


# --- manifests ---------------------------------------------------------------

def read_manifests(github: GitHub, package: str, version: str, repo: str, ref: str) -> dict[str, str]:
    folder = f"{package_folder(package)}/{version}"
    ref = urllib.parse.quote(ref, safe="")
    entries = github.get(f"/repos/{repo}/contents/{folder}?ref={ref}")
    files = {entry["name"]: github.get(f"/repos/{repo}/contents/{entry['path']}?ref={ref}", raw=True)
             for entry in entries if entry["name"].endswith(".yaml")}
    if f"{package}.installer.yaml" not in files:
        raise RuntimeError(f"no installer manifest in {repo}/{folder}")
    return files


def release_hashes(release: dict) -> dict[str, str]:
    """SHA-256 of each file in the release, from GitHub's own digests."""
    hashes = {}
    for asset in release["assets"]:
        digest = asset.get("digest") or ""
        if re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
            hashes[asset["name"]] = digest[7:].upper()
    return hashes


def update_manifests(files: dict[str, str], old: str, release: dict, privacy: str | None = None) -> dict[str, str]:
    """The same manifests for the new release. Raises Skip if a download is missing."""
    tag, new = release["tag_name"], release["tag_name"].removeprefix("v")
    hashes = release_hashes(release)

    def new_link(match: re.Match) -> str:
        name = urllib.parse.unquote(match["name"]).replace(old, new)
        if name not in hashes:
            parts = any(asset["name"].startswith(name + ".part") for asset in release["assets"])
            reason = "is published in parts, and winget installs single files only" if parts else "is not in the release"
            raise Skip(f"{new} can't be submitted: {name} {reason}")
        return (f"{match['lead']}{match['base']}{tag}/{urllib.parse.quote(name)}"
                f"{match['between']}{hashes[name]}")

    updated = {}
    for filename, text in files.items():
        text, count = re.subn(rf"(?m)^(PackageVersion: )(['\"]?){re.escape(old)}\2(?=\r?$)", rf"\g<1>\g<2>{new}\g<2>", text)
        if count != 1:
            raise RuntimeError(f"{filename}: expected one PackageVersion {old}")
        text = re.sub(r"(?m)^(ReleaseNotesUrl: \S+/releases/tag/)\S+", rf"\g<1>{tag}", text)
        if privacy and ".locale." in filename and not re.search(r"(?m)^PrivacyUrl:", text):
            text, count = re.subn(r"(?m)^(PublisherSupportUrl: \S+)(\r?\n)", rf"\g<1>\g<2>PrivacyUrl: {privacy}\g<2>", text)
            if count != 1:
                raise RuntimeError(f"{filename}: no PublisherSupportUrl to put the privacy policy after")
        if filename.endswith(".installer.yaml"):
            text = re.sub(r"(?m)^(\s*ReleaseDate: )\S+", rf"\g<1>{release['published_at'][:10]}", text)
            links = len(re.findall(r"(?m)^\s*(?:- )?InstallerUrl:", text))
            text, count = re.subn(
                r"(?m)^(?P<lead>\s*(?:- )?InstallerUrl: )(?P<base>https://github\.com/[^/\s]+/[^/\s]+/releases/download/)"
                r"[^/\s]+/(?P<name>\S+)(?P<between>\r?\n\s*InstallerSha256: )[0-9A-Fa-f]{64}", new_link, text)
            if not links or count != links:
                raise RuntimeError(f"{filename}: {links} installer link(s) but {count} could be updated")
        updated[filename] = text
    return updated


# --- submitting --------------------------------------------------------------

def body(package: str, version: str, release: dict, new_package: bool, replaces: list[int]) -> str:
    kind = "New package" if new_package else "New version"
    lines = [f"{kind}: **{package} {version}**, from {release['html_url']}.", ""]
    if replaces:
        lines += ["Replaces " + ", ".join(f"#{number}" for number in replaces) + ", which had an older version.", ""]
    lines += ["The manifest is the previous one with its version, installer links, SHA256 hashes and release date "
              "updated. The hashes are GitHub's digests of the release files.", "",
              "- [x] Checked that there aren't other open pull requests for the same manifest update/change",
              "- [x] This PR only modifies one (1) manifest"]
    return "\n".join(lines)


def push_branch(github: GitHub, package: str, version: str, files: dict[str, str]) -> str:
    """Commit the manifests to a new branch of the fork and return its name."""
    branch = f"{package}-{version}"
    if github.find(f"/repos/{FORK}/git/ref/heads/{urllib.parse.quote(branch)}"):
        branch += f"-{os.environ.get('GITHUB_RUN_ID') or os.getpid()}"
    base = github.get(f"/repos/{UPSTREAM}/git/ref/heads/master")["object"]["sha"]
    tree_base = github.find(f"/repos/{FORK}/git/commits/{base}")
    if tree_base is None:  # the fork does not have winget's newest commit, so start from its own master
        base = github.get(f"/repos/{FORK}/git/ref/heads/master")["object"]["sha"]
        tree_base = github.get(f"/repos/{FORK}/git/commits/{base}")
    folder = f"{package_folder(package)}/{version}"
    tree = github.request("POST", f"/repos/{FORK}/git/trees", {
        "base_tree": tree_base["tree"]["sha"],
        "tree": [{"path": f"{folder}/{name}", "mode": "100644", "type": "blob", "content": text}
                 for name, text in sorted(files.items())]})
    commit = github.request("POST", f"/repos/{FORK}/git/commits", {
        "message": f"{package} version {version}", "tree": tree["sha"], "parents": [base],
        "author": AUTHOR, "committer": AUTHOR})
    github.request("POST", f"/repos/{FORK}/git/refs", {"ref": f"refs/heads/{branch}", "sha": commit["sha"]})
    return branch


def submit(github: GitHub, package: str, version: str, release: dict, files: dict[str, str],
           new_package: bool, replaced: list[dict]) -> int:
    """Close the replaced pull requests and open the new one. Returns its number."""
    branch = push_branch(github, package, version, files)
    closed = []
    try:
        for old in replaced:
            github.request("PATCH", f"/repos/{UPSTREAM}/pulls/{old['number']}", {"state": "closed"})
            closed.append(old)
        kind = "New package" if new_package else "New version"
        created = github.request("POST", f"/repos/{UPSTREAM}/pulls", {
            "title": f"{kind}: {package} version {version}", "head": f"{OWNER}:{branch}", "base": "master",
            "body": body(package, version, release, new_package, [old["number"] for old in replaced]),
            "maintainer_can_modify": True})
    except Exception:
        for old in closed:  # never leave the app without a pull request
            github.request("PATCH", f"/repos/{UPSTREAM}/pulls/{old['number']}", {"state": "open"})
        raise
    for old in replaced:
        github.request("POST", f"/repos/{UPSTREAM}/issues/{old['number']}/comments",
                       {"body": f"Replaced by #{created['number']}, which has version {version}."})
    return created["number"]


def check(github: GitHub, package: str, repo: str, ours: list[dict], others: list[dict],
          dry_run: bool, resubmit: bool) -> str:
    """Bring one app up to date and describe what happened."""
    release = github.get(f"/repos/{repo}/releases/latest")
    version = release["tag_name"].removeprefix("v")
    if not version_key(version):
        raise Skip(f"its latest release is named {release['tag_name']}, which is not a version number")
    merged = merged_version(github, package)
    if merged and version_key(merged) >= version_key(version):
        return f"{merged} is in winget"

    pulls = pull_requests(github, package, [pr["number"] for pr in ours if title_has(package, pr["title"])])
    waiting = [pr for pr in pulls if pr["state"] == "open"]
    for pr in waiting:
        if version_key(pr["version"]) >= version_key(version):
            return f"{pr['version']} is waiting in #{pr['number']}"
    for pr in waiting:
        if any(label["name"] == APPROVED for label in pr["labels"]):
            raise Skip(f"#{pr['number']} ({pr['version']}) is approved and about to merge; {version} follows on the next run")
    for pr in others:
        if title_has(package, pr["title"]) and submitted_version(github, package, pr["number"]) == version:
            return f"{version} is waiting in #{pr['number']} by {pr['user']['login']}"
    for pr in pulls:
        if pr["state"] == "closed" and not pr["merged_at"] and pr["version"] == version and not resubmit:
            raise Skip(f"#{pr['number']} for {version} was closed without merging; run with resubmit to send it again")

    if waiting:
        newest = max(waiting, key=lambda pr: (version_key(pr["version"]), pr["number"]))
        previous, files = newest["version"], read_manifests(github, package, newest["version"], FORK, newest["head"]["ref"])
    elif merged:
        previous, files = merged, read_manifests(github, package, merged, UPSTREAM, "master")
    else:
        raise Skip("it has never been submitted; the first version is sent by hand")
    files = update_manifests(files, previous, release, PRIVACY.get(package))

    replacing = ", ".join(f"#{pr['number']} ({pr['version']})" for pr in waiting)
    if dry_run:
        return f"would submit {version}" + (f" and close {replacing}" if replacing else f" (winget has {merged})")
    number = submit(github, package, version, release, files, merged is None, waiting)
    return f"submitted {version} in #{number}" + (f" and closed {replacing}" if replacing else "")


def main() -> int:
    parser = argparse.ArgumentParser(description="Submit new app releases to winget.")
    parser.add_argument("packages", nargs="*", metavar="PACKAGE", help="only these packages (default: all)")
    parser.add_argument("--dry-run", action="store_true", help="report only, change nothing")
    parser.add_argument("--resubmit", action="store_true", help="send a version again after its pull request was closed")
    args = parser.parse_args()
    names = {name.lower(): name for name in APPS}
    unknown = [name for name in args.packages if name.lower() not in names]
    if unknown:
        parser.error(f"unknown package: {', '.join(unknown)}")
    selected = [names[name.lower()] for name in args.packages] or list(APPS)

    token = os.environ.get("WINGET_TOKEN", "").strip()
    dry_run = args.dry_run or not token
    if not token:
        print("WINGET_TOKEN is not set, so this run only reports.")
    github = GitHub(token or os.environ.get("GITHUB_TOKEN", "").strip())
    ours = search(github, f"author:{OWNER}")
    others = search(github, f'is:open -author:{OWNER} in:title "{OWNER}."')

    failed = False
    for package in selected:
        try:
            print(f"{package}: {check(github, package, APPS[package], ours, others, dry_run, args.resubmit)}")
        except Skip as reason:
            print(f"{package}: skipped, {reason}")
        except Exception as error:  # noqa: BLE001 - one app must not stop the others
            failed = True
            print(f"::error::{package}: {error}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
