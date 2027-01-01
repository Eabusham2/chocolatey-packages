"""Tests for scripts/winget.py against an in-memory GitHub."""
import pathlib
import re
import sys
import unittest
import urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import winget  # noqa: E402

PACKAGE, REPO = "Eabusham2.MangumSI", "Eabusham2/Mangum-SI"
FOLDER = "manifests/e/Eabusham2/MangumSI"


def manifests(version, hash_digit="A"):
    link = f"https://github.com/{REPO}/releases/download/v{version}/App-{version}-"
    return {
        f"{PACKAGE}.yaml": f"PackageIdentifier: {PACKAGE}\nPackageVersion: {version}\nManifestType: version\n",
        f"{PACKAGE}.locale.en-US.yaml":
            f"PackageVersion: {version}\nPrivacyUrl: https://example.com/privacy\n"
            f"Description: Needs runtime {version} or later\n"
            f"ReleaseNotesUrl: https://github.com/{REPO}/releases/tag/v{version}\n",
        f"{PACKAGE}.installer.yaml":
            f"PackageVersion: {version}\nReleaseDate: 2026-01-01\nInstallers:\n"
            + "".join(f"- Architecture: {arch}\n  InstallerUrl: {link}{arch}.exe\n  InstallerSha256: {hash_digit * 64}\n"
                      for arch in ("x64", "arm64")),
    }


def release(version, names=None, tag=None):
    names = names if names is not None else [f"App-{version}-x64.exe", f"App-{version}-arm64.exe"]
    return {"tag_name": tag or f"v{version}", "published_at": "2026-12-26T00:56:48Z",
            "html_url": f"https://github.com/{REPO}/releases/tag/v{version}",
            "assets": [{"name": name, "digest": "sha256:" + f"{index + 1:x}" * 64} for index, name in enumerate(names)]}


class FakeGitHub:
    def __init__(self, latest, merged=()):
        self.latest, self.pulls, self.comments, self.log = latest, {}, {}, []
        self.upstream = {v: manifests(v) for v in merged}
        self.fork, self.trees, self.commits = {"master": {}}, {}, {}
        self.fail_create = False

    def add_pull(self, number, version, state="open", labels=(), merged=False, user="Eabusham2", branch=None, files=None):
        branch = branch or f"{PACKAGE}-{version}"
        self.fork[branch] = {version: files or manifests(version)}
        self.pulls[number] = {"number": number, "title": f"New package: {PACKAGE} version {version}", "state": state,
                              "labels": [{"name": name} for name in labels], "merged_at": "x" if merged else None,
                              "user": {"login": user}, "head": {"ref": branch}, "files_version": version}

    def ours(self):
        return [pr for pr in self.pulls.values() if pr["user"]["login"] == "Eabusham2"]

    def others(self):
        return [pr for pr in self.pulls.values() if pr["user"]["login"] != "Eabusham2" and pr["state"] == "open"]

    def open_pulls(self):
        return sorted(n for n, pr in self.pulls.items() if pr["state"] == "open")

    def find(self, path, raw=False):
        try:
            return self.get(path, raw)
        except winget.ApiError as error:
            if error.status == 404:
                return None
            raise

    def get(self, path, raw=False):
        path = urllib.parse.unquote(path)
        missing = winget.ApiError(404, "Not Found")
        if path == f"/repos/{REPO}/releases/latest":
            return self.latest
        if match := re.fullmatch(rf"/repos/(\S+?)/contents/{FOLDER}(?:/([^/?]+))?(?:/([^/?]+))?\?ref=(\S+)", path):
            repo, version, name, ref = match.groups()
            store = self.upstream if repo == winget.UPSTREAM else self.fork.get(ref)
            if store is None or not store or (version and version not in store):
                raise missing
            if name:
                return store[version][name]
            names = store[version] if version else store
            return [{"name": n, "path": f"{FOLDER}/{version}/{n}" if version else n, "type": "file" if version else "dir"}
                    for n in names]
        if match := re.fullmatch(rf"/repos/{winget.FORK}/git/matching-refs/heads/(\S+)", path):
            return [{"ref": f"refs/heads/{branch}"} for branch in self.fork if branch.startswith(match[1])]
        if match := re.fullmatch(rf"/repos/{winget.UPSTREAM}/pulls\?state=all&head=Eabusham2:(\S+)", path):
            return [pr for pr in self.ours() if pr["head"]["ref"] == match[1]]
        if match := re.fullmatch(rf"/repos/{winget.UPSTREAM}/pulls/(\d+)/files\?per_page=100", path):
            version = self.pulls[int(match[1])]["files_version"]
            return [{"filename": f"{FOLDER}/{version}/x.yaml", "status": "added"}]
        if match := re.fullmatch(rf"/repos/{winget.UPSTREAM}/pulls/(\d+)", path):
            return self.pulls[int(match[1])]
        if match := re.fullmatch(r"/repos/(\S+)/git/ref/heads/(\S+)", path):
            if match[1] == winget.FORK and match[2] not in self.fork:
                raise missing
            return {"object": {"sha": "up" if match[1] == winget.UPSTREAM else "forkmaster"}}
        if match := re.fullmatch(rf"/repos/{winget.FORK}/git/commits/(\S+)", path):
            if match[1] == "up" and getattr(self, "fork_behind", False):
                raise missing
            return {"tree": {"sha": "tree-" + match[1]}}
        raise AssertionError(f"unexpected GET {path}")

    def request(self, method, path, body=None, raw=False):
        self.log.append((method, path))
        fork, upstream = f"/repos/{winget.FORK}", f"/repos/{winget.UPSTREAM}"
        if (method, path) == ("POST", f"{fork}/git/trees"):
            self.trees["t"] = {entry["path"]: entry["content"] for entry in body["tree"]}
            return {"sha": "t"}
        if (method, path) == ("POST", f"{fork}/git/commits"):
            self.commit = body
            return {"sha": "c"}
        if (method, path) == ("POST", f"{fork}/git/refs"):
            files, branch = self.trees["t"], body["ref"].removeprefix("refs/heads/")
            version = next(iter(files)).split("/")[4]
            self.fork[branch] = {version: {p.split("/")[-1]: text for p, text in files.items()}}
            return {}
        if (method, path) == ("POST", f"{upstream}/pulls"):
            if self.fail_create:
                raise winget.ApiError(422, "Validation Failed")
            number, branch = max(self.pulls, default=100) + 1, body["head"].split(":")[1]
            version = next(iter(self.fork[branch]))
            self.pulls[number] = {"number": number, "title": body["title"], "body": body["body"], "state": "open", "labels": [],
                                  "merged_at": None, "user": {"login": "Eabusham2"}, "head": {"ref": branch}, "files_version": version}
            return self.pulls[number]
        if match := re.fullmatch(rf"{upstream}/pulls/(\d+)", path):
            self.pulls[int(match[1])].update(body)
            return {}
        if match := re.fullmatch(rf"{upstream}/issues/(\d+)/comments", path):
            self.comments[int(match[1])] = body["body"]
            return {}
        raise AssertionError(f"unexpected {method} {path}")

    def run(self, dry_run=False, resubmit=False, listed=True):
        return winget.check(self, PACKAGE, REPO, self.ours() if listed else [], self.others(), dry_run, resubmit)


class WingetTests(unittest.TestCase):
    def test_current_version_needs_nothing(self):
        github = FakeGitHub(release("3.0.10"), merged=["3.0.9", "3.0.10"])
        self.assertEqual(github.run(), "3.0.10 is in winget")
        self.assertEqual(github.log, [])

    def test_versions_compare_as_numbers(self):
        self.assertGreater(winget.version_key("3.0.10"), winget.version_key("3.0.9"))
        github = FakeGitHub(release("3.0.10"), merged=["3.0.9"])
        self.assertIn("submitted 3.0.10", github.run())

    def test_new_version_of_a_merged_package(self):
        github = FakeGitHub(release("2.0.0"), merged=["1.0.0"])
        github.add_pull(50, "1.0.0", state="closed", merged=True)
        self.assertEqual(github.run(), "submitted 2.0.0 in #51")
        self.assertEqual(github.pulls[51]["title"], f"New version: {PACKAGE} version 2.0.0")
        self.assertEqual(github.commit["author"]["name"], "Eabusham2")

    def test_older_pull_request_is_closed_and_replaced(self):
        github = FakeGitHub(release("3.0.10"))
        github.add_pull(50, "3.0.8")
        self.assertEqual(github.run(), "submitted 3.0.10 in #51 and closed #50 (3.0.8)")
        self.assertEqual(github.open_pulls(), [51])
        self.assertEqual(github.comments, {50: "Replaced by #51, which has version 3.0.10."})
        self.assertEqual(github.pulls[51]["title"], f"New package: {PACKAGE} version 3.0.10")
        self.assertIn("Replaces #50", github.pulls[51]["body"])
        steps = [path for method, path in github.log if "/pulls" in path]
        self.assertLess(steps.index(f"/repos/{winget.UPSTREAM}/pulls/50"), steps.index(f"/repos/{winget.UPSTREAM}/pulls"))

    def test_replacement_keeps_changes_and_updates_every_field(self):
        github = FakeGitHub(release("3.0.10"), merged=["3.0.7"])
        files = manifests("3.0.8")
        files[f"{PACKAGE}.locale.en-US.yaml"] += "Moniker: asked-by-a-moderator\n"
        github.add_pull(50, "3.0.8", files=files)
        github.run()
        new = github.fork[f"{PACKAGE}-3.0.10"]["3.0.10"]
        locale, installer = new[f"{PACKAGE}.locale.en-US.yaml"], new[f"{PACKAGE}.installer.yaml"]
        self.assertIn("PrivacyUrl: https://example.com/privacy", locale)
        self.assertIn("Moniker: asked-by-a-moderator", locale)
        self.assertIn("releases/tag/v3.0.10\n", locale)
        self.assertIn("Needs runtime 3.0.8 or later", locale)
        self.assertIn("ReleaseDate: 2026-12-26", installer)
        self.assertIn(f"download/v3.0.10/App-3.0.10-x64.exe\n  InstallerSha256: {'1' * 64}", installer)
        self.assertIn(f"download/v3.0.10/App-3.0.10-arm64.exe\n  InstallerSha256: {'2' * 64}", installer)
        self.assertNotIn("3.0.8", installer)

    def test_missing_privacy_link_is_added_once(self):
        link = "https://example.com/app-privacy"
        files = {"a.locale.en-US.yaml": "PackageVersion: 1.0\nPublisherSupportUrl: https://example.com/issues\nAuthor: me\n"}
        new = {"tag_name": "v1.1", "published_at": "2027-01-01T00:00:00Z", "assets": []}
        once = winget.update_manifests(files, "1.0", new, link)["a.locale.en-US.yaml"]
        self.assertEqual(once, "PackageVersion: 1.1\nPublisherSupportUrl: https://example.com/issues\n"
                               f"PrivacyUrl: {link}\nAuthor: me\n")
        again = winget.update_manifests({"a.locale.en-US.yaml": once}, "1.1", {**new, "tag_name": "v1.2"}, link)
        self.assertEqual(again["a.locale.en-US.yaml"].count("PrivacyUrl:"), 1)
        self.assertNotIn("PrivacyUrl", winget.update_manifests(files, "1.0", new)["a.locale.en-US.yaml"])

    def test_every_older_pull_request_is_replaced(self):
        github = FakeGitHub(release("3.0.10"))
        github.add_pull(50, "3.0.8")
        github.add_pull(51, "3.0.9")
        github.run()
        self.assertEqual(github.open_pulls(), [52])

    def test_second_run_does_nothing(self):
        github = FakeGitHub(release("3.0.10"))
        github.add_pull(50, "3.0.8")
        github.run()
        before = len(github.log)
        self.assertEqual(github.run(listed=False), "3.0.10 is waiting in #51")  # even before search lists it
        self.assertEqual(len(github.log), before)

    def test_approved_pull_request_is_left_to_merge(self):
        github = FakeGitHub(release("3.0.10"))
        github.add_pull(50, "3.0.8", labels=[winget.APPROVED])
        with self.assertRaisesRegex(winget.Skip, "approved"):
            github.run()
        self.assertEqual(github.open_pulls(), [50])

    def test_someone_elses_pull_request_is_not_duplicated(self):
        github = FakeGitHub(release("2.0.0"), merged=["1.0.0"])
        github.add_pull(50, "2.0.0", user="someone", branch="theirs")
        self.assertEqual(github.run(), "2.0.0 is waiting in #50 by someone")

    def test_closed_version_is_not_sent_again(self):
        github = FakeGitHub(release("2.0.0"), merged=["1.0.0"])
        github.add_pull(50, "2.0.0", state="closed")
        with self.assertRaisesRegex(winget.Skip, "closed without merging"):
            github.run()
        self.assertEqual(github.run(resubmit=True), "submitted 2.0.0 in #51")
        self.assertNotEqual(github.pulls[51]["head"]["ref"], github.pulls[50]["head"]["ref"])

    def test_split_release_is_skipped_and_keeps_the_old_pull_request(self):
        names = ["App-3.0.10-x64.exe.part000", "App-3.0.10-x64.exe.part001", "App-3.0.10-arm64.exe"]
        github = FakeGitHub(release("3.0.10", names))
        github.add_pull(50, "3.0.8")
        with self.assertRaisesRegex(winget.Skip, "published in parts"):
            github.run()
        self.assertEqual(github.open_pulls(), [50])

    def test_failed_submission_reopens_the_old_pull_request(self):
        github = FakeGitHub(release("3.0.10"))
        github.add_pull(50, "3.0.8")
        github.fail_create = True
        with self.assertRaises(winget.ApiError):
            github.run()
        self.assertEqual(github.open_pulls(), [50])

    def test_dry_run_changes_nothing(self):
        github = FakeGitHub(release("3.0.10"))
        github.add_pull(50, "3.0.8")
        self.assertEqual(github.run(dry_run=True), "would submit 3.0.10 and close #50 (3.0.8)")
        self.assertEqual(github.log, [])

    def test_fork_that_is_behind_still_works(self):
        github = FakeGitHub(release("2.0.0"), merged=["1.0.0"])
        github.fork_behind = True
        github.run()
        self.assertEqual(github.commit["parents"], ["forkmaster"])

    def test_release_without_a_version_and_unknown_package_are_skipped(self):
        with self.assertRaisesRegex(winget.Skip, "not a version number"):
            FakeGitHub(release("1.0.0", tag="latest")).run()
        with self.assertRaisesRegex(winget.Skip, "never been submitted"):
            FakeGitHub(release("1.0.0")).run()

    def test_similar_package_names_do_not_match(self):
        self.assertTrue(winget.title_has("Eabusham2.CMDspy", "New package: Eabusham2.CMDspy version 1.1.72"))
        self.assertFalse(winget.title_has("Eabusham2.CMDspy", "New package: Eabusham2.CMDspyPro version 1.0"))


if __name__ == "__main__":
    unittest.main()
