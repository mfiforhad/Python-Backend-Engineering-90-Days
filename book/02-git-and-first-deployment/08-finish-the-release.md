# 02.8 — Finish the Release

Update project documentation, changelog, and semantic version tags.

## Part H — Finish the release

### H.1 Update the README

Make sure the README includes:

- What the project is.
- The live URL.
- Requirements.
- How to run locally.
- Endpoints.
- How to test.
- How to deploy.
- Project structure.

> **Analogy:** The README is the front door of your repository. Recruiters and teammates read it before they read your code. A locked door with no sign gets no visitors.

### H.2 Update the CHANGELOG

`FILE: CHANGELOG.md`

```markdown
# Changelog

All notable changes to this project are documented here.

## [0.1.0] - 2026-11-22

### Added

- Hello API with `/`, `/health`, and `/config` endpoints.
- `/version` endpoint.
- Render deployment with a health check.
- Rollback practice.
```

> **Analogy:** A CHANGELOG is the project's diary. It answers "what changed?" without reading every commit.

### H.3 Tag v0.1.0

Create an annotated tag for the release:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Stage docs | `git add README.md CHANGELOG.md` | `git add README.md CHANGELOG.md` | `git add README.md CHANGELOG.md` |
| Commit | `git commit -m "docs: document v0.1.0"` | `git commit -m "docs: document v0.1.0"` | `git commit -m "docs: document v0.1.0"` |
| Create tag | `git tag -a v0.1.0 -m "Hello API v0.1.0"` | `git tag -a v0.1.0 -m "Hello API v0.1.0"` | `git tag -a v0.1.0 -m "Hello API v0.1.0"` |

Check:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| List tags | `git tag` | `git tag` | `git tag` |
| Show tag | `git show v0.1.0 --stat` | `git show v0.1.0 --stat` | `git show v0.1.0 --stat` |

`EXPECTED:` the tag exists and points to the documentation commit.

> **Analogy:** A tag is a bookmark in history. `-a` makes it annotated (with a message, author, date). Lightweight tags (`git tag v0.1.0`) are just pointers; annotated tags are signed records.

### H.4 Push the tag

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Push commits | `git push` | `git push` | `git push` |
| Push tag | `git push origin v0.1.0` | `git push origin v0.1.0` | `git push origin v0.1.0` |

Tags are not pushed by a normal `git push` unless you configure it. Push the tag explicitly.

> **Tag vs release:** A tag is a Git label. A GitHub Release is a tag plus notes and downloadable artifacts. You can create a release from the tag later:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Create release | `gh release create v0.1.0 --generate-notes` | `gh release create v0.1.0 --generate-notes` | `gh release create v0.1.0 --generate-notes` |

> **Analogy:** Pushing the tag is putting the bookmark in the library catalog. Creating a release is printing the book jacket with the tag on it.

### Checkpoint H

- [ ] README is complete.
- [ ] CHANGELOG has `0.1.0`.
- [ ] `v0.1.0` tag exists locally.
- [ ] `v0.1.0` tag exists on GitHub.
- [ ] The deployed app still returns `200` on `/health`.

## Production considerations (Part H)

- **Semantic versioning:** Use `MAJOR.MINOR.PATCH` (e.g., `v1.2.3`). Tag every release. Automate with `semantic-release` or `changesets` when scaling.
- **Changelog maintenance:** Keep it updated per PR. Tools like `auto-changelog` or `conventional-changelog` generate it from commit messages.
- **Release artifacts:** For libraries, publish to PyPI/npm. For services, the container image or deploy is the artifact. GitHub Releases are for human consumption.
- **Rollback tags:** Tagging before deploy (`v0.1.0-pre-deploy`) enables instant `git checkout` rollback. Consider a `deploy/<env>/<timestamp>` tag pattern.
- **Documentation sync:** README and CHANGELOG must match the tagged version. CI can verify links and version references.

## Security notes (Part H)

- **Tag signing:** Use signed tags (`git tag -s`) for release integrity. Verify with `git tag -v`.
- **Release artifacts:** Never include secrets in release notes or assets. `gh release create --generate-notes` pulls from commit messages — ensure they're clean.
- **Supply chain:** Pin GitHub Action versions to SHA (e.g., `actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683`) for immutable references.
- **Access control:** Only maintainers should create tags and releases. Use GitHub Environments with required reviewers for production deployments.

---

## Hint-Ladder Exercises (Part H)

### Exercise H.1 — Complete release flow
**Task:** Update README, CHANGELOG, create annotated tag, push tag, create GitHub release.

**Hint 1:** Edit README.md and CHANGELOG.md with current info.
**Hint 2:** `git add README.md CHANGELOG.md && git commit -m "docs: document v0.1.0"`
**Hint 3:** `git tag -a v0.1.0 -m "Hello API v0.1.0"`
**Hint 4:** `git push && git push origin v0.1.0`
**Hint 5:** `gh release create v0.1.0 --generate-notes`

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
# Edit README.md and CHANGELOG.md first
git add README.md CHANGELOG.md
git commit -m "docs: document v0.1.0"
git tag -a v0.1.0 -m "Hello API v0.1.0"
git push
git push origin v0.1.0
gh release create v0.1.0 --generate-notes
```

</details>

### Exercise H.2 — Verify tag and release
**Task:** Confirm the tag points to the right commit and release appears on GitHub.

**Hint 1:** `git tag` lists all tags.
**Hint 2:** `git show v0.1.0 --stat` shows the tagged commit.
**Hint 3:** Visit `https://github.com/<user>/task-api/releases` to see the release.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git tag
git show v0.1.0 --stat
# Open browser to verify release page
```

</details>

### Exercise H.3 — Semantic versioning practice
**Task:** Simulate a patch, minor, and major release with tags.

**Hint 1:** `git tag -a v0.1.1 -m "Patch: fix typo"` (bug fix)
**Hint 2:** `git tag -a v0.2.0 -m "Minor: add new endpoint"` (new feature, backward compatible)
**Hint 3:** `git tag -a v1.0.0 -m "Major: breaking API change"` (breaking change)
**Hint 4:** `git tag --sort=-v:refname` lists tags in version order.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git tag -a v0.1.1 -m "Patch: fix typo"
git tag -a v0.2.0 -m "Minor: add new endpoint"
git tag -a v1.0.0 -m "Major: breaking API change"
git tag --sort=-v:refname
```

</details>

---

## Active recall — Part H

**Basic (5):** What creates an annotated tag? How do you push a tag? Tag vs release? What is semantic versioning? What belongs in a changelog?
**Conceptual (5):** Why tag every release? How does semver signal compatibility? What does `gh release create --generate-notes` do? How can releases be automated? How do feature flags reduce release coordination?
**Coding (3):** Update the changelog; create an annotated tag; push it; create a GitHub release; verify the tag.
**Real-world scenario (2):** You tagged the wrong commit; how do you fix it safely? You need a hotfix release; what version bump do you choose?
**Explain it to a child (1):** Explain a release to a 10-year-old.
