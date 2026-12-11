---
name: release
description: Release the WatchTalk Watch app (scope watchos) the one uniform way. Use when the owner asks what is unreleased, to release or ship the Watch app, cut a version, upload it to TestFlight, or fix a release that did not publish; also /release.
---

# Release

This repository has one scope, `watchos`, released the same way as the
server in [watchtalk-server](https://github.com/WatchTalk/watchtalk-server). The scripts and CI do the fixed steps;
this skill picks the version, writes the release pull request, and asks the
owner at the gate: merging.

```text
/release watchos -> scripts/release.py prepare -> release PR -> owner: "merge" -> release.yml tags -> testflight.yml
```

Read `docs/RELEASING.md` first; it is the contract this skill follows.

| Scope | Changelog | Publishes | On this Mac |
| --- | --- | --- | --- |
| `watchos` | `CHANGELOG.md` | TestFlight + Release | TestFlight app |

## Gates (never skip)

- Merge a pull request only after the owner says to merge that one.
- Do not push release tags by hand. `release.yml` tags on merge; if it did
  not, use the fallback below.
- A Watch app release runs on a macOS runner (about 15 minutes, billed at
  10x). Say so when proposing one.

## /release status

```sh
python3 scripts/release.py status
```

Report the scope's version, whether it is tagged, unreleased entries, and code
commits since the last tag. A scope with commits but no entries needs entries
before it can be released; offer to write them from the commit subjects.

## /release watchos [patch|minor|major|X.Y.Z]

1. `git fetch origin`, then work in a new worktree from `origin/main` on
   branch `release/<scope>-vX.Y.Z` (for example `release/watchos-v0.5.0`).
2. Read `## [Unreleased]`. Without a bump given: `major` for a breaking
   change to the wire protocol, `minor` for any `Added`, else `patch`. State
   the choice and why in one line.
3. Protocol check: an entry that changes `docs/SPEC.md` section 6 (the
   wire protocol) must name the server version it needs. If that version is
   unreleased in watchtalk-server, say that the server release comes first.
4. `python3 scripts/release.py prepare watchos <bump>`. It raises the version
   and moves the entries into
   `## [X.Y.Z] - <today>` with its links. Check the diff.
5. Commit `[<scope>] Release X.Y.Z`, push, and open the pull request. Body:
   the release notes, and "Merging tags `<scope>/vX.Y.Z` and publishes it."
6. Wait for the checks: `gh pr checks <n> --watch`. Then tell the owner it is
   ready and stop until they say merge.
7. After merging: find the Release run for the merge commit and watch it.

   ```sh
   gh run list --workflow release.yml --limit 3
   gh run watch <id> --exit-status
   gh release view <scope>/vX.Y.Z
   ```

8. Report the TestFlight build number from the release notes. The
   owner gets it from TestFlight once Apple finishes processing (automatic
   updates on the iPhone install it, and the Watch app with it).

## When a release did not publish

- `release.yml` did not tag (no version raise, missing changelog section):
  fix on `main` through a pull request, or, for a version already on `main`
  with its section, `gh workflow run release.yml -f scope=<scope>`.
- The tag exists but publishing failed: read the failed run
  (`gh run view <id> --log-failed`), fix through a pull request, then re-run
  the failed jobs of that Release run (`gh run rerun <id> --failed`); the
  publish job checks out the tag, so a fix that must be in the release needs
  a new patch version instead.
- A changelog check failed on a pull request: add the entry, or the owner
  labels it `no-changelog` (docs-only or internal changes).
