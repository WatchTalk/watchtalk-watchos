"""Tests for scripts/release.py. Run: python3 -m unittest discover -s scripts -p 'test_*.py'"""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release  # noqa: E402

CHANGELOG = """# Changelog

Intro.

## [Unreleased]

### Fixed

- A fix
  over two lines.

## [0.1.0] - 2026-11-30

### Added

- First.

[Unreleased]: https://example.com/compare/watchos/v0.1.0...main
[0.1.0]: https://example.com/releases/tag/watchos/v0.1.0
"""

# MARK: - Helpers


class Repo:
    """A throwaway git repository laid out like this one, with release.ROOT pointed at it."""

    def __init__(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        self.git("init", "-q", "-b", "main")
        self.saved_root, release.ROOT = release.ROOT, self.root

    def close(self):
        release.ROOT = self.saved_root
        self.dir.cleanup()

    def git(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.root), "-c", "user.name=test", "-c", "user.email=test@example.com", *args],
            check=True, capture_output=True, text=True,
        ).stdout.strip()

    def write(self, path, text):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)

    def commit(self, message="change"):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def app(self, version, changelog=CHANGELOG):
        self.write("Config/Base.xcconfig", f"PRODUCT_NAME = WatchTalk\nMARKETING_VERSION = {version}\n")
        self.write("CHANGELOG.md", changelog)


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        release.main(list(argv))
    return out.getvalue()


# MARK: - Pure functions


class Versions(unittest.TestCase):
    def test_bumps(self):
        self.assertEqual([release.bumped("1.2.3", h) for h in ("patch", "minor", "major", "1.3.0")],
                         ["1.2.4", "1.3.0", "2.0.0", "1.3.0"])

    def test_a_version_must_rise(self):
        with self.assertRaises(SystemExit):
            release.bumped("1.2.3", "1.2.3")
        with self.assertRaises(SystemExit):
            release.bumped("1.2.3", "next")


class Changelog(unittest.TestCase):
    scope = release.SCOPES["watchos"]

    def test_release_moves_unreleased_into_the_version(self):
        text = release.release_changelog(self.scope, CHANGELOG, "0.2.0", "2026-12-01")
        self.assertEqual(release.entries(release.section(text, "Unreleased")), [])
        self.assertEqual(release.section(text, "0.2.0"), "### Fixed\n\n- A fix\n  over two lines.")
        self.assertIn("## [Unreleased]\n\n## [0.2.0] - 2026-12-01\n\n### Fixed", text)
        self.assertIn(f"[Unreleased]: {release.REPO_URL}/compare/watchos/v0.2.0...main\n"
                      f"[0.2.0]: {release.REPO_URL}/releases/tag/watchos/v0.2.0\n[0.1.0]:", text)
        self.assertEqual(release.section(text, "0.1.0"), "### Added\n\n- First.")

    def test_nothing_unreleased_is_refused(self):
        empty = release.release_changelog(self.scope, CHANGELOG, "0.2.0", "2026-12-01")
        with self.assertRaises(SystemExit):
            release.release_changelog(self.scope, empty, "0.3.0", "2026-12-02")

    def test_a_changelog_without_links_gets_them(self):
        text = release.release_changelog(self.scope, "# C\n\n## [Unreleased]\n\n- One.\n", "0.1.0", "2026-12-01")
        self.assertTrue(text.endswith(f"[0.1.0]: {release.REPO_URL}/releases/tag/watchos/v0.1.0\n"))


class Owners(unittest.TestCase):
    def test_paths(self):
        cases = {
            "WatchTalk/App/WatchTalkApp.swift": "watchos",
            "WatchTalkWidgets/WatchTalkWidgets.swift": "watchos",
            "Config/Base.xcconfig": "watchos",
            "WatchTalkTests/WireMessageTests.swift": None,
            "README.md": None,
            "docs/SPEC.md": None,
            "scripts/release.py": None,
            ".github/workflows/release.yml": None,
        }
        for path, scope in cases.items():
            found = release.owner(path)
            self.assertEqual(found.name if found else None, scope, path)


# MARK: - Against git


class Pending(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.repo.app("0.1.0")
        self.first = self.repo.commit()

    def tearDown(self):
        self.repo.close()

    def pending(self, *args):
        return json.loads(run("pending", "--json", *args))

    def test_a_raised_version_with_its_section_is_tagged(self):
        self.repo.app("0.2.0", release.release_changelog(release.SCOPES["watchos"], CHANGELOG, "0.2.0", "d"))
        after = self.repo.commit()
        self.assertEqual(self.pending("--before", self.first, "--after", after),
                         [{"scope": "watchos", "version": "0.2.0", "tag": "watchos/v0.2.0"}])
        self.repo.git("tag", "watchos/v0.2.0")
        self.assertEqual(self.pending("--before", self.first, "--after", after), [])

    def test_no_section_no_raise_or_a_new_version_file_is_not_tagged(self):
        self.repo.app("0.2.0")  # No ## [0.2.0].
        after = self.repo.commit()
        self.assertEqual(self.pending("--before", self.first, "--after", after), [])
        self.repo.git("rm", "-q", "Config/Base.xcconfig")
        gone = self.repo.commit()
        self.repo.app("0.3.0", release.release_changelog(release.SCOPES["watchos"], CHANGELOG, "0.3.0", "d"))
        back = self.repo.commit()
        self.assertEqual(self.pending("--before", gone, "--after", back), [])

    def test_a_scope_asked_for_is_tagged_at_its_current_version(self):
        self.assertEqual([p["tag"] for p in self.pending("--scope", "watchos")], ["watchos/v0.1.0"])


class ChangelogCheck(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.repo.app("0.1.0")
        self.repo.write("WatchTalk/App/WatchTalkApp.swift", "one\n")
        self.base = self.repo.commit()

    def tearDown(self):
        self.repo.close()

    def check(self, head):
        try:
            run("check-changelog", "--base", self.base, "--head", head)
        except SystemExit as e:
            return e.code
        return 0

    def test_code_without_an_entry_fails_and_with_one_passes(self):
        self.repo.write("WatchTalk/App/WatchTalkApp.swift", "two\n")
        self.assertEqual(self.check(self.repo.commit()), 1)
        self.repo.app("0.1.0", CHANGELOG.replace("- A fix\n", "- Another.\n- A fix\n"))
        self.assertEqual(self.check(self.repo.commit()), 0)

    def test_docs_and_tests_need_no_entry(self):
        self.repo.write("README.md", "docs\n")
        self.repo.write("WatchTalkTests/AppTests.swift", "test\n")
        self.assertEqual(self.check(self.repo.commit()), 0)

    def test_a_release_pull_request_passes(self):
        self.repo.app("0.2.0", release.release_changelog(release.SCOPES["watchos"], CHANGELOG, "0.2.0", "d"))
        self.assertEqual(self.check(self.repo.commit()), 0)


if __name__ == "__main__":
    unittest.main()
