# 02.1 — Git Mental Model

Understand Git snapshots, the working tree, staging, commits, and branches.

## Part A — The Git mental model

### A.1 Snapshots, not diffs

Git stores **snapshots** of your project. Each commit points to a complete tree of files plus metadata. Git can compute diffs, but the underlying model is snapshots.

Think of it as a video game save system:

- A commit is a save file.
- A branch is a parallel save file.
- `main` is the save you intend to keep working.
- A pull request is a review before merging a parallel save back.

> **Analogy:** A commit is like a photograph of your entire project at a moment in time. `git add` puts a photo in the stack to be developed. `git commit` develops it and files it in the archive. `git push` sends a copy to the off-site backup.

### A.2 The four places your code lives

| Place | What it is | Command that moves code there |
|---|---|---|
| **Working tree** | Your actual files | Edit in VS Code |
| **Staging area** | Changes selected for the next commit | `git add` |
| **Local repository** | Commits on your machine | `git commit` |
| **Remote** | GitHub's copy | `git push` |

A change travels:

```text
working tree → staging area → local repository → remote
             git add        git commit         git push
```

> **Analogy:** The working tree is your desk. The staging area is a tray of papers you've decided to file. The local repository is your filing cabinet. The remote is the off-site backup in a fireproof vault.

### A.3 What a commit contains

A commit contains:

- A snapshot of the tracked files.
- A pointer to the parent commit.
- The author and committer.
- A timestamp.
- A message.
- A unique hash such as `a1b2c3d`.

The hash is how Git names the commit. You will use short hashes in commands.

> **Analogy:** A commit is a sealed envelope containing a complete project photo, a note saying which envelope came before it, your signature, the date, a message, and a tamper-proof ID number.

### A.4 The commit graph and branches

```mermaid
flowchart LR
    A["commit A"] --> B["commit B"] --> C["commit C"]
    C --> D["feature/version"]
    C --> E["main"]
    D --> F["merge"]
    E --> F
```

```mermaid
graph TD
    Commit["Commit\n(snapshot + parent + metadata)"]
    Branch["Branch\n(movable pointer to commit)"]
    HEAD["HEAD\n(points to current branch)"]
    Remote["Remote\n(GitHub's copy)"]

    Commit --> Branch
    Branch --> HEAD
    Branch --> Remote

    style Commit fill:#e1f5ff
    style Branch fill:#fff4e1
    style HEAD fill:#f0e1ff
    style Remote fill:#e1ffe1
```

A branch is just a movable pointer to a commit. Creating a branch is cheap. Switching branches changes which snapshot is in your working tree.

`HEAD` points to your current branch and commit. `HEAD -> main` means you are on `main`.

> **Analogy:** A branch is like a bookmark in a book. Moving the bookmark doesn't copy pages; it just marks a different place. `HEAD` is your finger on the current page.

### Checkpoint A

- [ ] I can explain the working tree, staging area, local repository, and remote.
- [ ] I can explain what a commit contains.
- [ ] I can explain what a branch is.
- [ ] I know what `HEAD` means.

## Production considerations (Part A)

- The four-area mental model (working tree, staging area, local repo, remote) maps directly to CI/CD pipelines: source → build → artifact registry → deployment target.
- In production systems, the "remote" is often an artifact repository (Docker registry, PyPI, npm) rather than a Git host.
- Branch strategies (GitFlow, trunk-based) are the production expression of the branch pointer concept.

## Security notes (Part A)

- Never commit secrets. The staging area is a safety net—review `git diff --staged` before committing.
- Signed commits (`git commit -S`) provide non-repudiation in regulated environments.
- The commit hash is a cryptographic fingerprint; tampering with history changes all subsequent hashes.

---

## Hint-Ladder Exercises (Part A)

### Exercise A.1 — Visualize the four areas
**Task:** Create a temporary folder, initialize Git, create a file, and trace it through all four areas.

**Hint 1:** `mkdir git-demo && cd git-demo && git init`
**Hint 2:** Create a file, run `git status`, then `git add`, then `git status` again.
**Hint 3:** Commit, then run `git status` and `git log --oneline`.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
mkdir git-demo
cd git-demo
git init
echo "hello" > file.txt
git status
git add file.txt
git status
git commit -m "initial"
git status
git log --oneline
```

</details>

### Exercise A.2 — Inspect a commit
**Task:** Look at the raw content of the commit you just created.

**Hint 1:** Use `git show --stat HEAD` to see metadata and files.
**Hint 2:** Use `git cat-file -p HEAD` to see the raw commit object.
**Hint 3:** Notice the tree, parent, author, committer, and message fields.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git show --stat HEAD
git cat-file -p HEAD
```

</details>

### Exercise A.3 — Branch and switch
**Task:** Create a branch, make a change, switch back, and observe the working tree change.

**Hint 1:** `git switch -c feature/test`
**Hint 2:** Edit a file, commit, then `git switch main`.
**Hint 3:** Check the file content—it reverts to the main version.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git switch -c feature/test
echo "feature" > file.txt
git add file.txt
git commit -m "feature change"
git switch main
type file.txt
```

</details>

---

## Active recall — Part A

**Basic (5):** What are the four Git areas? What is a commit hash? What does `HEAD` point to? What is the difference between `git add` and `git commit`? Why is a branch cheap?
**Conceptual (5):** Snapshot vs diff model? Why content-addressable hashes? What happens to the working tree when you switch branches? Branch vs tag? Merge vs rebase?
**Coding (3):** Run `git status`; stage and commit a change; create and switch to a branch; show the graph; inspect one commit.
**Real-world scenario (2):** A colleague only knows SVN; explain the staging area. You are in a detached HEAD; how do you recover?
**Explain it to a child (1):** Explain the four-area model with a physical analogy.
