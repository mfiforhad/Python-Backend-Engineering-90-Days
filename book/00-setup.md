# 00 — Setup: Install Everything and Verify It Works

| | |
|---|---|
| **You are here** | The very beginning. No backend, SQL, Docker, or deployment experience is required. |
| **What you will build** | A working Windows development environment, a `backend-journey` workspace, a running PostgreSQL database, and a verified toolchain. |
| **Time** | 60–90 minutes. Docker downloads may take longer. |
| **Prerequisites** | Windows 10 or 11, internet access, permission to install software, about 10 GB of free disk space. |

## Why setup matters

Most beginner frustration does not come from FastAPI or SQL. It comes from a broken environment: the wrong Python, a missing command, a port already in use, or Docker not running.

This chapter removes those problems first. You will install each tool, run a verification command, and see the expected result before moving on.

> **Rule:** Do not skip a checkpoint. Later chapters assume every tool here works.

## What you will have at the end

- [ ] PowerShell open and comfortable to use
- [ ] Python 3.12+ installed and verified
- [ ] `uv` installed and verified
- [ ] Git installed, with your name and email configured
- [ ] A GitHub account and GitHub CLI authentication
- [ ] VS Code installed with the course extensions
- [ ] Docker Desktop installed and running
- [ ] PostgreSQL running in Docker
- [ ] A `backend-journey` workspace
- [ ] A `hello.py` program run through `uv`
- [ ] A local web server opened in the browser
- [ ] A real SQL query run through `psql`

## New terms

Read this table once. You do not need to memorize it. Every term appears again in context.

| Term | Plain English | Example |
|---|---|---|
| **Terminal** | A text window where you type commands instead of clicking buttons. | PowerShell |
| **PowerShell** | The default command shell on modern Windows. | `PS C:\Users\You>` |
| **Command** | An instruction typed into the terminal. | `pwd` |
| **PATH** | A list of folders Windows searches when you type a command. | `uv` is found in `...\.local\bin` |
| **CLI** | Command-line interface: a program you use by typing, not clicking. | `git`, `docker`, `psql` |
| **Package manager** | A tool that downloads and installs software for you. | `winget` |
| **Python interpreter** | The program that reads and runs Python code. | `python.exe` |
| **`py` launcher** | A Windows tool that finds installed Python versions. | `py --version` |
| **Virtual environment** | A private folder of packages for one project. | `.venv` |
| **Dependency** | A library your project needs. | `fastapi` |
| **`uv`** | A fast Python package and environment manager. | `uv add fastapi` |
| **`pip`** | Python’s traditional package installer. | `pip install fastapi` |
| **`venv`** | Python’s built-in tool for creating virtual environments. | `python -m venv .venv` |
| **Lockfile** | A file that records exact dependency versions. | `uv.lock` |
| **Alias** | A short name that points to another command. | PowerShell `curl` → `Invoke-WebRequest` |
| **Git** | A version control system that records changes to files. | `git commit` |
| **Repository** | A folder tracked by Git. | `backend-journey` |
| **GitHub** | A website that hosts Git repositories. | `github.com` |
| **Personal Access Token (PAT)** | A long random password used for Git/GitHub access. | GitHub token |
| **Docker image** | A read-only recipe for a container. | `postgres:16` |
| **Container** | A running instance of an image. | `backend-journey-db` |
| **WSL2** | Windows Subsystem for Linux 2, used by Docker Desktop. | Docker backend |
| **PostgreSQL** | A relational database server. | `postgres` |
| **Superuser** | The all-powerful default database admin account. | `postgres` |
| **`psql`** | The command-line client for PostgreSQL. | `psql -U app -d app` |
| **Port** | A number that identifies a service on a machine. | `5432` |
| **`localhost`** | Your own computer. | `127.0.0.1` |
| **`curl`** | A command-line HTTP client. | `curl.exe -I https://example.com` |
| **Environment variable** | A named value a program reads at runtime. | `POSTGRES_PASSWORD` |

## How to read this chapter

- `RUN IN: PowerShell` means type the command in a PowerShell window.
- `RUN IN: CMD` means type the command in a Command Prompt (`cmd.exe`) window.
- `RUN IN: Git Bash` means type the command in a Git Bash window.
- `RUN IN: Any shell` means the command works in PowerShell, CMD, and Git Bash.
- `FILE:` means create or edit a file in VS Code.
- `EXPECTED:` means sample output. Your version numbers may differ.
- `CHECKPOINT:` means stop and verify before continuing.
- Replace placeholders such as `<your-name>` and `<your-email>`. Do not type the angle brackets.
- Do not copy the `PS C:\...>` prompt. Copy only the command.
- Run commands from the folder named in the step.

> **Copy-paste rule:** If a command fails, do not paste a different command you found online. Read the error, check the **Common errors** section, and fix one thing at a time.

> **Shell note:** This chapter shows PowerShell commands as the primary shell. Each command block also includes CMD and Git Bash variants where they differ. The behavior is the same; only syntax changes.

---

## Setup at a glance

```mermaid
flowchart LR
    A["Open terminal"] --> B["Install tools"]
    B --> C["Verify versions"]
    C --> D["Create workspace"]
    D --> E["Create uv project"]
    E --> F["Start PostgreSQL"]
    F --> G["Run first query"]
    G --> H["Final verification"]
```

```mermaid
graph TD
    Terminal["Terminal (PowerShell / CMD / Git Bash)"]
    Python["Python + uv"]
    Git["Git + GitHub"]
    Docker["Docker"]
    VSCode["VS Code"]
    FastAPI["FastAPI Backend"]
    Postgres["PostgreSQL Container"]

    Terminal --> Python
    Terminal --> Git
    Terminal --> Docker
    Terminal --> VSCode
    Python --> FastAPI
    Git --> FastAPI
    Docker --> Postgres
    VSCode --> FastAPI
    FastAPI --> Postgres

    style Terminal fill:#e1f5ff
    style Python fill:#fff4e1
    style Git fill:#f0e1ff
    style Docker fill:#e1ffe1
    style VSCode fill:#ffe1e1
    style FastAPI fill:#ffffe1
    style Postgres fill:#ffe1f0
```

> **Diagram insight:** The terminal is your primary interface. Everything else is a tool that the terminal orchestrates.

## Part A — Open the terminal and learn five commands

### A.1 Open PowerShell

1. Press the **Windows** key.
2. Type `PowerShell`.
3. Click **Windows PowerShell**.
4. A blue window opens with a prompt like:

```text
PS C:\Users\<your-name>>
```

The `PS` means PowerShell. The path after it is your current folder.

> **Do not run everything as administrator.** Use a normal PowerShell window. Windows will ask for permission when an install needs it.

### A.2 Find where you are: `pwd`

`RUN IN: PowerShell`

```powershell
pwd
```

`EXPECTED:` a path such as `C:\Users\<your-name>`.

`pwd` means “print working directory.” It answers: “Which folder am I in right now?”

> **Analogy:** `pwd` is like asking a GPS "Where am I?" It tells you your exact location in the filesystem.

### A.2 Find where you are: `pwd`

`RUN IN: PowerShell`

```powershell
pwd
```

`EXPECTED:` a path such as `C:\Users\<your-name>`.

`pwd` means “print working directory.” It answers: “Which folder am I in right now?”

> **Analogy:** `pwd` is like asking a GPS "Where am I?" It tells you your exact location in the filesystem.



```mermaid
graph TD
    Root["C:\\ (root)"]
    Users["Users\\"]
    YourName["<your-name>\\"]
    Documents["Documents\\"]
    Projects["projects\\"]
    BackendJourney["backend-journey\\"]
    HelloBackend["hello-backend\\"]

    Root --> Users
    Users --> YourName
    YourName --> Documents
    YourName --> Projects
    Projects --> BackendJourney
    BackendJourney --> HelloBackend

    style Root fill:#ffcccc
    style Users fill:#ffe0cc
    style YourName fill:#ffffcc
    style Documents fill:#ccffcc
    style Projects fill:#ccffff
    style BackendJourney fill:#ccccff
    style HelloBackend fill:#ffccff
```

> **Diagram insight:** Each indentation level is a folder. `pwd` shows your current position in this tree.

### A.3 List files: `ls`

`RUN IN: PowerShell`

```powershell
ls
```

`RUN IN: CMD`

```cmd
dir
```

`RUN IN: Git Bash`

```bash
ls
```

`EXPECTED:` a list of folders such as `Desktop`, `Documents`, and `Downloads`.

`ls` is short for “list.” In PowerShell it is an alias for `Get-ChildItem`.

> **Analogy:** `ls` is like opening a drawer and seeing what’s inside.

### A.4 Move between folders: `cd`

`RUN IN: PowerShell`

```powershell
cd Documents
pwd
```

`RUN IN: CMD`

```cmd
cd Documents
cd
```

`RUN IN: Git Bash`

```bash
cd Documents
pwd
```

`EXPECTED:` a path ending in `\Documents`.

To go up one folder:

```powershell
cd ..
pwd
```

`RUN IN: CMD`

```cmd
cd ..
cd
```

`RUN IN: Git Bash`

```bash
cd ..
pwd
```

To go to the root of the current drive:

```powershell
cd \
pwd
```

`RUN IN: CMD`

```cmd
cd \
cd
```

`RUN IN: Git Bash`

```bash
cd /
pwd
```

`cd` means “change directory.”

> **Paths with spaces:** wrap the path in quotes. Example: `cd "My Projects"`.

> **Analogy:** `cd` is like walking from one room to another in a house.

### A.5 Create a folder: `mkdir`

`RUN IN: PowerShell`

```powershell
cd C:\Users\<your-name>
mkdir practice
cd practice
pwd
```

`RUN IN: CMD`

```cmd
cd C:\Users\<your-name>
mkdir practice
cd practice
cd
```

`RUN IN: Git Bash`

```bash
cd ~/projects
mkdir practice
cd practice
pwd
```

`EXPECTED:` a path ending in `\practice`.

`mkdir` means “make directory.”

> **Analogy:** `mkdir` is like building a new room in your house.

### A.6 Stop a running command: `Ctrl+C`

Some commands keep running, such as a web server. Press **Ctrl+C** in the terminal to stop the current command.

You will use this when you start a local server later.

### Checkpoint A

- [ ] You can open PowerShell.
- [ ] `pwd` shows your current folder.
- [ ] `ls` lists files.
- [ ] `cd` moves into and out of folders.
- [ ] `mkdir` creates a folder.
- [ ] You know how to stop a running command with `Ctrl+C`.

## Production considerations (Part A)

- In production, you will not type commands manually. You will use infrastructure-as-code (Terraform, Ansible) or container orchestration (Kubernetes).
- The terminal skills you learn here translate directly to SSH sessions on remote servers.

## Security notes (Part A)

- Never run commands from untrusted sources. The `powershell -ExecutionPolicy ByPass` pattern is used only for the official `uv` installer.
- Keep a log of what you install for audit purposes.

---

### Checkpoint A

- [ ] `pwd` shows your current folder.
- [ ] `ls` lists files.
- [ ] `cd` moves into and out of folders.
- [ ] `mkdir` creates a folder.
- [ ] You know how to stop a running command with `Ctrl+C`.

### Active recall — Part A

Answer with the book closed.

**Basic (5)**
1. What does `pwd` stand for?
2. What does `ls` do?
3. What does `cd ..` do?
4. What does `mkdir` do?
5. What does `Ctrl+C` do?

**Conceptual (5)**
6. What is the difference between `ls` and `ls -la`?
7. What is the difference between a relative path and an absolute path?
8. Why does `cd` with no arguments go to your home directory?
9. What is a shell prompt?
10. What is the difference between PowerShell, CMD, and Git Bash?

**Coding (3)**
11. Write the commands to: create a folder `test`, enter it, create a file `hello.txt`, go back up.
12. Write the PowerShell command to list all files including hidden ones.
13. Write the Git Bash command to show your home directory.

**Real-world scenario (2)**
14. You're in a deep folder and need to get to `C:\Users\You\Documents`. Fastest way?
15. A command is hanging. How do you stop it?

**Explain it to a child (1)**
16. How would you explain a folder to a 10-year-old?

---

## Part B — Install the tools

### B.1 Check `winget`

`winget` is the Windows package manager. It installs software from the command line.

`RUN IN: PowerShell`

```powershell
winget --version
```

`RUN IN: CMD`

```cmd
winget --version
```

`RUN IN: Git Bash`

```bash
winget.exe --version
```

`EXPECTED:` a version such as `v1.29.380`. Your number may be different.

If you see “`winget` is not recognized,” install **App Installer** from the Microsoft Store, then close and reopen PowerShell.

### B.2 Install Python 3.12+

Python runs your backend code.

First, check whether Python is already installed:

`RUN IN: PowerShell`

```powershell
py --version
python --version
```

`RUN IN: CMD`

```cmd
py --version
python --version
```

`RUN IN: Git Bash`

```bash
py.exe --version
python.exe --version
```

If both show `Python 3.12` or newer, skip the install and go to **Verify Python**.

Otherwise, install Python 3.12:

`RUN IN: PowerShell`

```powershell
winget install -e --id Python.Python.3.12
```

What the flags mean:

- `install` tells `winget` to install a package.
- `-e` means “exact match.” It prevents `winget` from installing a similarly named package.
- `--id Python.Python.3.12` is the package identifier.

After the install finishes, **close PowerShell and open it again**. This refreshes PATH.

#### Verify Python

`RUN IN: PowerShell`

```powershell
py --version
python --version
py -0p
```

`RUN IN: CMD`

```cmd
py --version
python --version
py -0p
```

`RUN IN: Git Bash`

```bash
py.exe --version
python.exe --version
py.exe -0p
```

`EXPECTED:` something like:

```text
Python 3.12.10
Python 3.12.10
 -V:3.12 *        C:\Users\<your-name>\AppData\Local\Programs\Python\Python312\python.exe
```

Your exact version and path may differ. The important part is `3.12` or newer.

#### Why `py` and `python` can differ

- `py` is the **Python launcher**. It finds installed Python versions.
- `python` is the interpreter that happens to be first on PATH.

On Windows, `python` can sometimes open the Microsoft Store instead of running Python. If that happens:

1. Open **Settings**.
2. Go to **Apps → Advanced app settings → App execution aliases**.
3. Turn off `python.exe` and `python3.exe`.
4. Close and reopen PowerShell.
5. Run `python --version` again.

If `python` still misbehaves, use `py` for now. `uv` will manage its own Python anyway.

> **Why 3.12?** The course targets Python 3.12+. Python 3.13 also works. The examples are tested with 3.12/3.13.

### B.3 Install `uv`

`uv` installs Python versions, creates virtual environments, installs dependencies, and runs commands. This course uses it instead of juggling `pip` and `venv` by hand.

`RUN IN: PowerShell`

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

`RUN IN: CMD`

```cmd
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

`RUN IN: Git Bash`

```bash
powershell.exe -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

What this command means:

- `powershell` starts a child PowerShell process.
- `-ExecutionPolicy ByPass` allows this one install script to run.
- `-c` runs the command that follows.
- `irm` downloads the installer from the official Astral URL.
- `iex` runs the downloaded script.

> **Security note:** Only run install scripts from the official URL shown here. Do not run random PowerShell scripts from strangers.

Close and reopen PowerShell.

#### Verify `uv`

`RUN IN: PowerShell`

```powershell
uv --version
```

`RUN IN: CMD`

```cmd
uv --version
```

`RUN IN: Git Bash`

```bash
uv.exe --version
```

`EXPECTED:` something like:

```text
uv 0.12.7 (61291a8ca 2026-08-27 x86_64-pc-windows-msvc)
```

Your version may be newer.

If `uv` is not recognized:

1. Close and reopen PowerShell.
2. Run `where.exe uv`.
3. If it is still missing, run the installer again.
4. The installer usually adds `%USERPROFILE%\.local\bin` to PATH. If it did not, add that folder to PATH manually and reopen PowerShell.
5. If you installed `uv` with `pip`, it may be in your Python `Scripts` folder instead. Run `where.exe uv` to find it.

#### What `uv` does

- `uv init` creates a new Python project.
- `uv add` adds a dependency.
- `uv run` runs a command inside the project environment.
- `uv sync` installs exactly what the lockfile says.

You will use these four commands constantly.

> **When to use `uv` vs `venv`/`pip`:** Use `uv` for new projects and when you want speed and lockfiles. Use `venv`/`pip` if a team or CI system requires the traditional workflow. The idea is the same: an isolated environment plus installed dependencies.

### B.4 Install Git

Git records changes to your files. GitHub is a website that hosts Git repositories.

`RUN IN: PowerShell`

```powershell
winget install -e --id Git.Git
```

`RUN IN: CMD`

```cmd
winget install -e --id Git.Git
```

`RUN IN: Git Bash`

```bash
winget.exe install -e --id Git.Git
```

Close and reopen PowerShell.

#### Verify Git

`RUN IN: PowerShell`

```powershell
git --version
```

`RUN IN: CMD`

```cmd
git --version
```

`RUN IN: Git Bash`

```bash
git --version
```

`EXPECTED:` something like:

```text
git version 2.50.1.windows.1
```

#### Configure your Git identity

Git puts your name and email on every commit. Use the same email you will use on GitHub.

`RUN IN: PowerShell`

```powershell
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
git config --global --list
```

`RUN IN: CMD`

```cmd
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
git config --global --list
```

`RUN IN: Git Bash`

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
git config --global --list
```

Replace `Your Name` and `you@example.com` with your own details.

`EXPECTED:` lines including:

```text
user.name=Your Name
user.email=you@example.com
init.defaultbranch=main
```

`--global` means “for every repository on this computer.” A repository can override these values later.

> **Privacy:** If you do not want your real email in public commits, use the GitHub noreply address from your GitHub email settings.

### B.5 Create a GitHub account and authenticate

1. Open `https://github.com/` in your browser.
2. Create a free account.
3. Verify your email address.

Now install the GitHub CLI:

`RUN IN: PowerShell`

```powershell
winget install -e --id GitHub.cli
```

`RUN IN: CMD`

```cmd
winget install -e --id GitHub.cli
```

`RUN IN: Git Bash`

```bash
winget.exe install -e --id GitHub.cli
```

Close and reopen PowerShell.

`RUN IN: PowerShell`

```powershell
gh --version
gh auth login
```

`RUN IN: CMD`

```cmd
gh --version
gh auth login
```

`RUN IN: Git Bash`

```bash
gh --version
gh auth login
```

In the interactive prompts:

1. Choose **GitHub.com**.
2. Choose **HTTPS**.
3. Choose **Login with a web browser**.
4. Accept the default for any other prompt, such as “Authenticate Git with your GitHub credentials?”
5. Copy the one-time code, press Enter, and paste it in the browser.
6. Authorize GitHub CLI.

`EXPECTED:` a message like:

```text
Logged in to github.com as <your-username>
```

Check it:

```powershell
gh auth status
```

> **Never paste a personal access token into a chat, a README, or a commit.** Treat tokens like passwords.

If you prefer not to use `gh`, you can create a Personal Access Token in GitHub settings and use Git Credential Manager. The CLI path is shorter for beginners.

### B.6 Install VS Code

VS Code is the editor you will use for the rest of the course.

`RUN IN: PowerShell`

```powershell
winget install -e --id Microsoft.VisualStudioCode
```

`RUN IN: CMD`

```cmd
winget install -e --id Microsoft.VisualStudioCode
```

`RUN IN: Git Bash`

```bash
winget.exe install -e --id Microsoft.VisualStudioCode
```

Close and reopen PowerShell.

#### Verify VS Code

`RUN IN: PowerShell`

```powershell
code --version
```

`RUN IN: CMD`

```cmd
code --version
```

`RUN IN: Git Bash`

```bash
code --version
```

`EXPECTED:` three lines: a version such as `1.147.0`, a commit hash, and `x64`.

If `code` is not recognized:

1. Open VS Code.
2. Press **Ctrl+Shift+P**.
3. Type `Shell Command: Install 'code' command in PATH`.
4. Run it.
5. Close and reopen PowerShell.

#### Install the course extensions

`RUN IN: PowerShell`

```powershell
code --install-extension ms-python.python
code --install-extension ms-python.vscode-pylance
code --install-extension charliermarsh.ruff
code --install-extension ms-azuretools.vscode-docker
code --install-extension mtxr.sqltools
code --install-extension mtxr.sqltools-driver-pg
code --install-extension humao.rest-client
```

`RUN IN: CMD`

```cmd
code --install-extension ms-python.python
code --install-extension ms-python.vscode-pylance
code --install-extension charliermarsh.ruff
code --install-extension ms-azuretools.vscode-docker
code --install-extension mtxr.sqltools
code --install-extension mtxr.sqltools-driver-pg
code --install-extension humao.rest-client
```

`RUN IN: Git Bash`

```bash
code --install-extension ms-python.python
code --install-extension ms-python.vscode-pylance
code --install-extension charliermarsh.ruff
code --install-extension ms-azuretools.vscode-docker
code --install-extension mtxr.sqltools
code --install-extension mtxr.sqltools-driver-pg
code --install-extension humao.rest-client
```

Optional but useful:

```powershell
code --install-extension eamodio.gitlens
code --install-extension redhat.vscode-yaml
```

What each extension does:

| Extension | Why you need it |
|---|---|
| Python | Python language support |
| Pylance | Type checking and autocomplete |
| Ruff | Linting and formatting |
| Docker | Manage containers from VS Code |
| SQLTools | Run SQL and browse tables |
| SQLTools PostgreSQL driver | Connect SQLTools to PostgreSQL |
| REST Client | Send HTTP requests from a `.http` file |
| GitLens | See Git history inline (optional) |
| YAML | YAML validation for Docker Compose (optional) |

Verify:

```powershell
code --list-extensions
```

`EXPECTED:` a list that includes the extensions above.

### B.7 Install Docker Desktop

Docker runs PostgreSQL, Redis, and other services in containers. A container is an isolated process with its own filesystem and network.

`RUN IN: PowerShell`

```powershell
winget install -e --id Docker.DockerDesktop
```

`RUN IN: CMD`

```cmd
winget install -e --id Docker.DockerDesktop
```

`RUN IN: Git Bash`

```bash
winget.exe install -e --id Docker.DockerDesktop
```

Restart Windows if the installer asks.

After restart:

1. Open **Docker Desktop** from the Start menu.
2. Accept the license terms.
3. Wait until the whale icon says **Engine running**.

#### Verify Docker

`RUN IN: PowerShell`

```powershell
docker --version
docker compose version
docker run hello-world
```

`RUN IN: CMD`

```cmd
docker --version
docker compose version
docker run hello-world
```

`RUN IN: Git Bash`

```bash
docker --version
docker compose version
docker run hello-world
```

`EXPECTED:` version lines, then a message ending with:

```text
Hello from Docker!
This message shows that your installation appears to be working correctly.
```

What just happened:

- Docker downloaded the `hello-world` **image**.
- Docker created a **container** from that image.
- The container ran, printed the message, and exited.

The image is the recipe. The container is the running instance.

> **Docker Desktop license:** Docker Desktop is free for personal use, education, and small businesses, but larger organizations need a paid subscription. Check Docker’s current terms if you are using a work computer.

#### Common Docker errors

| Error | Cause | Fix |
|---|---|---|
| `cannot connect to the Docker daemon` | Docker Desktop is not running | Open Docker Desktop and wait for **Engine running** |
| `WSL 2 installation is incomplete` | WSL2 is missing or outdated | Run `wsl --install` in an administrator PowerShell, restart, then reopen Docker Desktop |
| `Hardware assisted virtualization` | Virtualization is disabled in BIOS/UEFI (the low-level setup screen you open before Windows starts) | Enable virtualization in BIOS, then restart |
| `Access is denied` | Wrong permissions or a locked file | Reopen PowerShell normally; do not force-run Docker as administrator unless Docker’s docs say so |

### B.8 Verify `curl`

`curl` sends HTTP requests from the terminal. You will use it to test APIs.

Windows 10 and 11 include `curl.exe`.

`RUN IN: PowerShell`

```powershell
curl.exe --version
```

`RUN IN: CMD`

```cmd
curl --version
```

`RUN IN: Git Bash`

```bash
curl --version
```

`EXPECTED:` something like:

```text
curl 8.14.1 (x86_64-w64-mingw32) libcurl/8.14.1 ...
```

Test a real request:

```powershell
curl.exe -I https://example.com
```

`RUN IN: CMD`

```cmd
curl -I https://example.com
```

`RUN IN: Git Bash`

```bash
curl -I https://example.com
```

`EXPECTED:` headers including:

```text
HTTP/1.1 200 OK
Content-Type: text/html; charset=utf-8
```

> **PowerShell alias warning:** In PowerShell, `curl` is an alias for `Invoke-WebRequest`, which behaves differently. Use `curl.exe` when you want real curl.

### Checkpoint B

- [ ] `py --version` shows Python 3.12+
- [ ] `uv --version` works
- [ ] `git --version` works
- [ ] `git config --global --list` shows your name and email
- [ ] `gh auth status` shows you are logged in
- [ ] `code --version` works
- [ ] `docker run hello-world` prints the success message
- [ ] `curl.exe -I https://example.com` returns `200 OK`

## Production considerations (Part B)

- Pin tool versions in CI/CD (e.g., `uv==0.12.7`) to ensure reproducible builds.
- Use a private package index (Artifactory, Nexus) instead of public PyPI for production dependencies.
- Store GitHub tokens in a secret manager, not in plain text.
- Use Docker images with known digests (`postgres@sha256:...`) instead of tags.

## Security notes (Part B)

- Never commit `.env` files or tokens to Git.
- Use `gh auth login` with a browser; never paste a token into the terminal.
- The `uv` installer runs a remote script; verify the URL is `https://astral.sh/uv/install.ps1`.
- Docker Desktop runs a VM; keep it updated for security patches.

---

### Recall set (Part B)

1. What is the Windows package manager? (`winget`)
2. Which tool installs Python versions and manages environments? (`uv`)
3. What command checks if Git is installed? (`git --version`)
4. How do you log into GitHub from the terminal? (`gh auth login`)
5. Which tool runs PostgreSQL in a container? (`docker`)

### Active recall — Part B

Answer with the book closed.

**Basic (5)**
1. What does `winget` do?
2. What does `uv` do?
3. What does `gh auth login` do?
4. What does `docker run hello-world` verify?
5. What does `curl.exe -I https://example.com` test?

**Conceptual (5)**
6. Why pin tool versions in CI/CD?
7. Why avoid OneDrive for development folders?
8. What is the difference between `curl` and `curl.exe` in PowerShell?
9. Why use a private package index in production?
10. What does `gh auth status` tell you?

**Coding (3)**
11. Write the `winget` command to install Python 3.12.
12. Write the command to verify Docker is working.
13. Write the command to check your Git identity.

**Real-world scenario (2)**
14. `uv --version` fails with "command not found". First thing to check?
15. `docker run hello-world` fails. Common causes?

**Explain it to a child (1)**
16. How would you explain a package manager to a 10-year-old?

---

## Part C — Create your workspace and run Python

### C.1 Choose a folder

Use a simple path without spaces and outside OneDrive:

```text
C:\Users\<your-name>\projects\backend-journey
```

Why:

- Spaces in paths break some command-line tools.
- OneDrive can lock files and slow down virtual environments and Docker volumes.
- A short path is easier to type.

### C.2 Create the workspace

`RUN IN: PowerShell`

```powershell
cd C:\Users\<your-name>
mkdir projects
cd projects
mkdir backend-journey
cd backend-journey
pwd
```

`RUN IN: CMD`

```cmd
cd C:\Users\<your-name>
mkdir projects
cd projects
mkdir backend-journey
cd backend-journey
cd
```

`RUN IN: Git Bash`

```bash
cd ~/projects
mkdir -p backend-journey
cd backend-journey
pwd
```

`EXPECTED:` a path ending in `\projects\backend-journey`.

### C.3 Open the workspace in VS Code

`RUN IN: PowerShell`

```powershell
code .
```

`RUN IN: CMD`

```cmd
code .
```

`RUN IN: Git Bash`

```bash
code .
```

The `.` means “this folder.” VS Code opens the `backend-journey` folder.

Inside VS Code:

- The **Explorer** is on the left.
- Open the integrated terminal with **Ctrl+`** (the backtick key, usually below Esc).
- The integrated terminal starts in the workspace folder.

### C.4 Create a README

`FILE: README.md`

Create `README.md` in the `backend-journey` folder and add:

```markdown
# Backend Journey

Goal: become a backend engineer who can build, test, deploy, and scale APIs.

Started: <today's date>

## Setup verified

- [ ] Python
- [ ] uv
- [ ] Git
- [ ] GitHub
- [ ] VS Code
- [ ] Docker
- [ ] PostgreSQL
- [ ] curl
```

This file is your progress note. Update it as you finish the setup.

### C.5 Create a practice Python project

`RUN IN: PowerShell` from `backend-journey`

```powershell
uv init --vcs none hello-backend
cd hello-backend
```

`RUN IN: CMD`

```cmd
uv init --vcs none hello-backend
cd hello-backend
```

`RUN IN: Git Bash`

```bash
uv init --vcs none hello-backend
cd hello-backend
```

`EXPECTED:` something like:

```text
Initialized project `hello-backend` at `C:\Users\<your-name>\projects\backend-journey\hello-backend`
```

`--vcs none` means “do not create a Git repository for this practice project.” Part 2 creates the real repository. This avoids a confusing nested repository inside your workspace.

`uv init` creates a small Python project with:

- `pyproject.toml` — project metadata and dependencies
- `.python-version` — the Python version this project uses
- `.venv/` — the virtual environment (created on first run)
- `uv.lock` — the exact versions uv resolved (created on first sync)
- `src/` — Python package code
- `README.md` — a starter readme

> **What is a virtual environment?** A private folder of packages for one project. If project A needs FastAPI 0.115 and project B needs 0.100, separate environments stop them from fighting.

### C.6 Run Python inside the project

`RUN IN: PowerShell` from `hello-backend`

```powershell
uv run python -c "import sys; print(sys.version); print(sys.executable)"
```

`RUN IN: CMD`

```cmd
uv run python -c "import sys; print(sys.version); print(sys.executable)"
```

`RUN IN: Git Bash`

```bash
uv run python -c "import sys; print(sys.version); print(sys.executable)"
```

`EXPECTED:` a Python version and a path inside `.venv`, for example:

```text
3.12.14 (main, Aug 25 2026, 14:01:42) [MSC v.1944 64 bit (AMD64)]
C:\Users\<your-name>\projects\backend-journey\hello-backend\.venv\Scripts\python.exe
```

What just happened:

- `uv run` checked the project.
- It created `.venv` if needed.
- It installed the project in editable mode (your code changes take effect without reinstalling).
- It ran `python` from that environment.

`uv` may download its own Python 3.12 even if you installed Python 3.13. That is normal. The `.python-version` file records the choice.

### C.7 Create and run your first file

> **Optional:** the generated project already includes a starter command. Run `uv run hello-backend` to see `Hello from hello-backend!`.

`FILE: hello.py`

Create `hello.py` inside `hello-backend`:

```python
print("Hello, backend!")
```

`RUN IN: PowerShell`

```powershell
uv run python hello.py
```

`RUN IN: CMD`

```cmd
uv run python hello.py
```

`RUN IN: Git Bash`

```bash
uv run python hello.py
```

`EXPECTED:`

```text
Hello, backend!
```

What just happened:

- `uv run` used the project’s `.venv`.
- `python hello.py` ran the file.
- The `print()` function wrote text to the terminal.

### C.8 Start a local web server

`RUN IN: PowerShell` from `hello-backend`

```powershell
uv run python -m http.server 8000
```

`RUN IN: CMD`

```cmd
uv run python -m http.server 8000
```

`RUN IN: Git Bash`

```bash
uv run python -m http.server 8000
```

`EXPECTED:` something like:

```text
Serving HTTP on 0.0.0.0 port 8000 (http://0.0.0.0:8000/) ...
```

Now open this URL in your browser:

```text
http://127.0.0.1:8000/
```

You should see a directory listing. `127.0.0.1` means “this computer.” `8000` is the port.

Stop the server with **Ctrl+C**.

If port 8000 is already in use, choose another port:

```powershell
uv run python -m http.server 8001
```

Then open `http://127.0.0.1:8001/`.

### Checkpoint C

- [ ] `backend-journey` exists.
- [ ] VS Code opens the folder with `code .`.
- [ ] `uv init --vcs none hello-backend` created a project.
- [ ] `uv run python hello.py` prints `Hello, backend!`.
- [ ] The local web server opens in the browser.
- [ ] You can stop the server with `Ctrl+C`.

## Production considerations (Part C)

- Use `uv lock` to generate a lockfile; commit it to Git.
- In CI, run `uv sync --frozen` to install exactly the locked versions.
- Avoid `python -m http.server` in production; use a proper web server (Nginx, Caddy) or ASGI server (Uvicorn, Hypercorn).

## Security notes (Part C)

- The `uv init` project is local only. Do not expose the local web server to the network.
- Keep `.venv` out of Git (add to `.gitignore`).

---

### Recall set (Part C)

1. How do you open the current folder in VS Code from the terminal? (`code .`)
2. What command initializes a new Python project with `uv`? (`uv init`)
3. How do you run a specific Python file using `uv`? (`uv run python filename.py`)

### Active recall — Part C

Answer with the book closed.

**Basic (5)**
1. What does `code .` do?
2. What does `uv init` create?
3. What does `uv run python hello.py` do?
4. What is a virtual environment?
5. Why is `.venv` in `.gitignore`?

**Conceptual (5)**
6. Why use `uv init` instead of manually creating files?
7. What is the difference between `uv add` and `uv run`?
8. Why avoid spaces in project paths?
9. Why avoid OneDrive for development folders?
10. What does `uv.lock` do?

**Coding (3)**
11. Write the commands to: create folder `myproject`, `cd` into it, `uv init`, `uv add requests`.
12. Write the command to run a Python script in the project's virtual environment.
13. Write the commands to create and activate a venv manually (without `uv`).

**Real-world scenario (2)**
14. `uv run python` says "No Python version found". Fix?
15. You accidentally committed `.venv`. How to fix?

**Explain it to a child (1)**
16. How would you explain a virtual environment to a 10-year-old?

---

## Part D — Start PostgreSQL and run a real query

```mermaid
graph LR
    Host["Your Computer (Host)"]
    Docker["Docker Desktop"]
    Container["PostgreSQL Container"]
    Volume["Data Volume (persistent)"]
    Network["Private Network"]
    App["Your Python App"]

    Host --> Docker
    Docker --> Container
    Container --> Volume
    Container --> Network
    App --> Network
    Network --> Container

    style Host fill:#e1f5ff
    style Docker fill:#fff4e1
    style Container fill:#e1ffe1
    style Volume fill:#ffffe1
    style Network fill:#f0e1ff
    style App fill:#ffe1e1
```

> **Diagram insight:** The container runs in isolation but communicates with your app through a private network. Data persists in a volume even when the container stops.

You have two options. Use **Docker Compose** unless Docker does not work on your machine.

### D.1 Option 1: PostgreSQL with Docker Compose (recommended)

Go back to the `backend-journey` folder:

`RUN IN: PowerShell`

```powershell
cd C:\Users\<your-name>\projects\backend-journey
pwd
```

`FILE: docker-compose.yml`

Create `docker-compose.yml` in `backend-journey`:

```yaml
services:
  db:
    image: postgres:16
    container_name: backend-journey-db
    environment:
      POSTGRES_USER: app
      POSTGRES_PASSWORD: app
      POSTGRES_DB: app
    ports:
      - "5433:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U app -d app"]
      interval: 5s
      timeout: 5s
      retries: 10

volumes:
  postgres_data:
```

What each part means:

| Line | Meaning |
|---|---|
| `services:` | The list of containers to run |
| `db:` | The service name; you will use it in Docker commands |
| `image: postgres:16` | Use the official PostgreSQL 16 image |
| `container_name` | Give the container a fixed name |
| `environment` | Create the user, password, and database on first start |
| `ports` | Map port `5433` on your computer to port `5432` in the container. We use `5433` on the host to avoid conflicts with any existing PostgreSQL installation. |
| `volumes` | Keep database data after the container stops |
| `healthcheck` | Tell Docker how to check whether PostgreSQL is ready |

> **Security note:** `app` / `app` is a local learning password. Never use it in production.

Start the database:

`RUN IN: PowerShell`

```powershell
docker compose up -d
```

`RUN IN: CMD`

```cmd
docker compose up -d
```

`RUN IN: Git Bash`

```bash
docker compose up -d
```

`EXPECTED:` something like:

```text
[+] Running 2/2
 ✔ Network backend-journey_default  Created
 ✔ Container backend-journey-db     Started
```

Check status:

```powershell
docker compose ps
```

`RUN IN: CMD`

```cmd
docker compose ps
```

`RUN IN: Git Bash`

```bash
docker compose ps
```

`EXPECTED:` the `db` service is `running` and, after a few seconds, `healthy`.

If it says `starting`, wait 10 seconds and run `docker compose ps` again.

Look at the logs:

```powershell
docker compose logs db
```

`RUN IN: CMD`

```cmd
docker compose logs db
```

`RUN IN: Git Bash`

```bash
docker compose logs db
```

`EXPECTED:` a line such as:

```text
database system is ready to accept connections
```

> **Connection detail:** inside the container, PostgreSQL listens on `5432`. On your computer, Docker exposes it on `5433`. When you connect from Python later, use `localhost:5433`.

### D.2 Connect with `psql`

`RUN IN: PowerShell` from `backend-journey`

```powershell
docker compose exec db psql -U app -d app
```

`RUN IN: CMD`

```cmd
docker compose exec db psql -U app -d app
```

`RUN IN: Git Bash`

```bash
docker compose exec db psql -U app -d app
```

`EXPECTED:` a prompt like:

```text
app=#
```

You are now inside the PostgreSQL shell. The `#` means you are connected as the `app` user to the `app` database. If you see `app=>` instead, you are a non-superuser; that is fine for these exercises.

Run a query:

`RUN IN: psql`

```sql
SELECT version();
```

`EXPECTED:` a long line starting with `PostgreSQL 16...`.

Run another:

```sql
SELECT current_database(), current_user;
```

`EXPECTED:`

```text
 current_database | current_user
------------------+--------------
 app              | app
(1 row)
```

Useful `psql` commands:

| Command | What it does |
|---|---|
| `\l` | List databases |
| `\dt` | List tables |
| `\d table_name` | Describe a table |
| `\?` | Help for `psql` commands |
| `\q` | Quit `psql` |

Quit:

`RUN IN: psql`

```sql
\q
```

### D.3 Stop, start, and remove the database

Stop the container but keep the data:

```powershell
docker compose stop
```

`RUN IN: CMD`

```cmd
docker compose stop
```

`RUN IN: Git Bash`

```bash
docker compose stop
```

Start it again:

```powershell
docker compose start
```

`RUN IN: CMD`

```cmd
docker compose start
```

`RUN IN: Git Bash`

```bash
docker compose start
```

Stop and remove the container and network, but keep the named volume:

```powershell
docker compose down
```

`RUN IN: CMD`

```cmd
docker compose down
```

`RUN IN: Git Bash`

```bash
docker compose down
```

Stop and remove everything, including the data:

```powershell
docker compose down -v
```

`RUN IN: CMD`

```cmd
docker compose down -v
```

`RUN IN: Git Bash`

```bash
docker compose down -v
```

> **Warning:** `docker compose down -v` deletes the database volume. Use it only when you want a completely fresh database.

### D.4 Option 2: Native PostgreSQL (alternative)

Use this if Docker does not work on your computer.

Install PostgreSQL 17:

`RUN IN: PowerShell`

```powershell
winget search PostgreSQL
winget install -e --id PostgreSQL.PostgreSQL.17
```

During installation, set a password for the `postgres` superuser and remember it.

If `psql` is not recognized, add the PostgreSQL `bin` folder to PATH. The default is:

```text
C:\Program Files\PostgreSQL\17\bin
```

Close and reopen PowerShell, then verify:

```powershell
psql --version
```

Connect:

```powershell
psql -U postgres -h localhost -p 5432
```

Enter the password you set during installation.

Create the app user and database:

`RUN IN: psql`

```sql
CREATE USER app WITH PASSWORD 'app';
CREATE DATABASE app OWNER app;
\c app
SELECT current_database(), current_user;
\q
```

If the `app` user or database already exists, skip that statement or choose different names.

> **Port conflict:** Docker uses host port `5433`, so it does not conflict with a native PostgreSQL server on `5432`. Inside the container, PostgreSQL still uses `5432`. If `5433` is also busy, change the host port to `5434` and use that number when connecting from Python. If you choose native PostgreSQL, connect from Python with `localhost:5432`.

### When to use Docker vs native PostgreSQL

| Situation | Use |
|---|---|
| Learning, repeatable setup, matching production | Docker Compose |
| Docker unavailable or too heavy | Native PostgreSQL |
| You need a GUI | pgAdmin, DBeaver, or SQLTools with either option |
| You want a disposable database | Docker Compose |

### Checkpoint D

- [ ] `docker compose ps` shows `db` as `healthy` (or native PostgreSQL is running)
- [ ] `psql` opens and shows `app=#` (or `app=>` for a non-superuser)
- [ ] `SELECT version();` returns a PostgreSQL version
- [ ] `SELECT current_database(), current_user;` returns `app | app`
- [ ] `\q` exits `psql`
- [ ] You know how to stop and start the database

## Production considerations (Part D)

- Use managed PostgreSQL (RDS, Cloud SQL, Azure Database) in production, not Docker Compose.
- Enable SSL/TLS for database connections.
- Set up automated backups and point-in-time recovery.
- Use connection pooling (PgBouncer) for high-concurrency applications.
- Monitor disk usage, connection count, and query latency.

## Security notes (Part D)

- The `app`/`app` password is for learning only. Use strong, unique passwords in production.
- Never expose PostgreSQL port (5432) to the internet. Use a VPC and security groups.
- Enable `pg_hba.conf` to restrict connections by IP and authentication method.
- Rotate passwords regularly and use IAM authentication where available.

---

### Recall set (Part D)

1. What command starts containers in the background? (`docker compose up -d`)
2. How do you see if your database container is healthy? (`docker compose ps`)

### Active recall — Part D

Answer with the book closed.

**Basic (5)**
1. What does `docker compose up -d` do?
2. What does `docker compose ps` show?
3. What does `psql -U app -d app` do?
4. What does `SELECT version();` return?
5. What does `\q` do in `psql`?

**Conceptual (5)**
6. Why map host port 5433 to container port 5432?
7. What is the difference between `docker compose up -d` and `docker compose up`?
8. Why use `app`/`app` only for learning?
9. What does `healthy` mean in `docker compose ps`?
10. Why not expose PostgreSQL port to the internet?

**Coding (3)**
11. Write the `docker compose up` command to start PostgreSQL in the background.
12. Write the `psql` command to connect as user `app` to database `app` on port 5433.
13. Write the SQL to show current database and user.

**Real-world scenario (2)**
14. `docker compose ps` shows `db` as `unhealthy`. Debug steps?
15. `psql` says "connection refused". Most likely cause?

**Explain it to a child (1)**
16. How would you explain a database container to a 10-year-old?

---

## Part E — Final verification

Run these checks from a normal PowerShell window. Check each box only when the command works.

| Check | Command | Expected |
|---|---|---|
| Python | `py --version` | `Python 3.12.x` or newer |
| Python interpreter | `python --version` | `Python 3.12.x` or newer |
| uv | `uv --version` | `uv 0.x.x` |
| Git | `git --version` | `git version 2.x` |
| Git name | `git config --global user.name` | Your name |
| Git email | `git config --global user.email` | Your email |
| GitHub CLI | `gh auth status` | Logged in |
| VS Code | `code --version` | A version line |
| Docker | `docker --version` | `Docker version X.Y.Z` |
| Docker Compose | `docker compose version` | `Docker Compose version vX` |
| Docker engine | `docker run hello-world` | `Hello from Docker!` |
| Database container | `docker compose ps` | `db` is `healthy` |
| SQL | `docker compose exec db psql -U app -d app -c "SELECT 1;"` | `1` |
| curl | `curl.exe -I https://example.com` | `HTTP/1.1 200 OK` |

If every row works, your environment is ready.

> **If Docker is not running:** open Docker Desktop, wait for **Engine running**, then retry the Docker rows. The rest of the setup can be completed without Docker, but you will need it for PostgreSQL.

---

## Common Windows errors and fixes

| Error | Why it happens | Fix |
|---|---|---|
| `python` opens the Microsoft Store | Windows app execution alias is intercepting it | Settings → Apps → Advanced app settings → App execution aliases → turn off `python.exe` and `python3.exe`; reopen PowerShell |
| `uv` is not recognized | PATH was not refreshed or the install folder is missing | Close/reopen PowerShell; run `where.exe uv`; rerun the installer; check `%USERPROFILE%\.local\bin` |
| `git` is not recognized | Git was installed after PowerShell opened | Close/reopen PowerShell; verify with `where.exe git` |
| `code` is not recognized | VS Code did not add itself to PATH | In VS Code: Ctrl+Shift+P → “Shell Command: Install 'code' command in PATH” |
| `winget` is not recognized | App Installer is missing | Install **App Installer** from the Microsoft Store |
| `Activate.ps1 cannot be loaded` | PowerShell execution policy blocks scripts | Use `uv run` instead of activating; or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `cannot connect to the Docker daemon` | Docker Desktop is not running | Open Docker Desktop and wait for **Engine running** |
| `port is already allocated` | Another service is using the port | Change the host port in `docker-compose.yml`, for example from `"5433:5432"` to `"5434:5432"` |
| `container name is already in use` | An old container with the same name exists | Run `docker compose down`, or `docker rm backend-journey-db` |
| `password authentication failed` | Wrong user, database, or password | Use `-U app -d app` and the password from `docker-compose.yml` |
| `psql: command not found` | `psql` is not on PATH | Use `docker compose exec db psql ...` or add PostgreSQL `bin` to PATH |
| `curl` output looks wrong | PowerShell aliases `curl` to `Invoke-WebRequest` | Use `curl.exe` |
| `http.server` says address already in use | Another process is using port 8000 | Use another port, such as `8001` |
| `pytest` not found | pytest not installed in the environment | Run `uv add --dev pytest` |
| `pytest` collects 0 tests | Test files/functions don't match naming convention | Name files `test_*.py`, functions `test_*` |
| `ruff` not found | Ruff not installed | Run `uv add --dev ruff` |
| `ruff` shows many errors | Code doesn't match style rules | Run `uv run ruff check --fix` then `uv run ruff format` |
| `mypy` not found | mypy not installed | Run `uv add --dev mypy` |
| `mypy` errors on imports | Missing stubs for third-party libs | Run `uv add --dev types-<package>` |
| `mypy` complains about untyped functions | `disallow_untyped_defs = true` | Add type hints or disable for test files |

---

### Recall set (Part E)

1. What does `SELECT version();` do? (Returns the PostgreSQL version)

### Active recall — Part E

Answer with the book closed.

**Basic (5)**
1. What does `py --version` show?
2. What does `uv --version` show?
3. What does `git config --global user.name` show?
4. What does `gh auth status` show?
5. What does `code --version` show?

**Conceptual (5)**
6. Why verify every tool before moving on?
7. What does it mean if `python --version` differs from `py --version`?
8. Why check `gh auth status`?
9. What if `docker --version` works but `docker compose ps` fails?
10. Why run these checks from a normal PowerShell window?

**Coding (3)**
11. Write a one-liner to check all tools at once.
12. Write the command to verify Git identity is set.
13. Write the command to verify VS Code CLI works.

**Real-world scenario (2)**
14. A check fails. What's your first step?
15. You're on a new machine. How long should setup take?

**Explain it to a child (1)**
16. How would you explain "verification" to a 10-year-old?

---

## Part F — Testing Primer — pytest

Testing ensures your code works and stays working. `pytest` is the standard Python test runner: fast, concise, and extensible.

### Why pytest?

| Tool | Purpose |
|---|---|
| `pytest` | Test discovery, running, and reporting |
| `pytest-cov` | Coverage reporting |
| `pytest-mock` | Mocking utilities (built on `unittest.mock`) |

**Analogy:** `pytest` is like a quality inspector on an assembly line — it automatically checks every unit (function) against specifications, flags defects, and produces a report.

### Install pytest

```powershell
uv add --dev pytest pytest-cov pytest-mock
```

**Verify:**

```powershell
uv run pytest --version
```

Expected: `pytest 8.x.x` (or newer).

### Shell variants

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Add pytest | `uv add --dev pytest pytest-cov pytest-mock` | `uv add --dev pytest pytest-cov pytest-mock` | `uv add --dev pytest pytest-cov pytest-mock` |
| Run tests | `uv run pytest` | `uv run pytest` | `uv run pytest` |
| Run with coverage | `uv run pytest --cov` | `uv run pytest --cov` | `uv run pytest --cov` |
| Run specific test | `uv run pytest tests/test_foo.py::test_bar` | `uv run pytest tests/test_foo.py::test_bar` | `uv run pytest tests/test_foo.py::test_bar` |

### Write your first test

Create `tests/test_sample.py`:

```python
def test_addition():
    assert 1 + 1 == 2
```

Run it:

```powershell
uv run pytest tests/test_sample.py -v
```

**Output:**

```
tests/test_sample.py::test_addition PASSED
```

### Pytest conventions (production pattern)

| Convention | Example | Why |
|---|---|---|
| File naming | `tests/test_*.py` or `tests/*_test.py` | Auto-discovery |
| Function naming | `def test_<what>_<expected>():` | Readable, searchable |
| Arrange-Act-Assert | Group setup, call, verify | Clear structure |
| Fixtures | `@pytest.fixture` for shared setup | Reusable, isolated |
| Parametrization | `@pytest.mark.parametrize` | Test multiple inputs |

### Run tests with coverage

```powershell
uv run pytest --cov=src --cov-report=term-missing
```

**Target:** Aim for **≥ 80% coverage** on business logic; 100% on pure functions.

### Mermaid: pytest test flow

```mermaid
flowchart TD
    A[Write test_*.py] --> B[uv run pytest]
    B --> C{All pass?}
    C -- Yes --> D[Commit / CI]
    C -- No --> E[Read failure output]
    E --> F[Fix code or test]
    F --> B
    D --> G[Coverage report]
    G --> H{≥ threshold?}
    H -- No --> I[Add missing tests]
    I --> B
```

### Production considerations

- Run tests in **CI on every push** (GitHub Actions, GitLab CI).
- Use `--cov-fail-under=80` to fail the build if coverage drops.
- Separate **unit** (`tests/unit`), **integration** (`tests/integration`), and **e2e** (`tests/e2e`) suites with markers.
- Keep tests **fast** (< 10 min total); move slow tests to a nightly suite.
- Use **testcontainers** or real DB for integration tests, not mocks.

### Security notes

- Never commit test files that contain real secrets (API keys, DB passwords).
- Use `.env.test` for test-specific config; add to `.gitignore`.
- Mock external HTTP calls with `pytest-mock` or `respx` — don't hit real APIs in CI.

### Exercises (Part F)

#### Exercise F1 — Add pytest and run a passing test  (time-box: 5 minutes)

Add pytest to your project, create a test file, and run it.

<details><summary>Hint 1 — direction</summary>Use `uv add --dev pytest`, then create `tests/test_demo.py` with a simple `assert`.</details>
<details><summary>Hint 2 — specific approach</summary>Run `uv run pytest tests/test_demo.py -v`.</details>
<details><summary>Full solution</summary>

```powershell
uv add --dev pytest
mkdir tests
```

`FILE: tests/test_demo.py`

```python
def test_true_is_true():
    assert True
```

```powershell
uv run pytest tests/test_demo.py -v
```

Expected: `PASSED`.

</details>

#### Exercise F2 — Write a parametrized test  (time-box: 5 minutes)

Test a function with multiple inputs using `@pytest.mark.parametrize`.

<details><summary>Hint 1 — direction</summary>Define a function `add(a, b)` and parametrize test cases.</details>
<details><summary>Hint 2 — specific approach</summary>Use `@pytest.mark.parametrize("a,b,expected", [(1,2,3), (0,0,0), (-1,1,0)])`.</details>
<details><summary>Full solution</summary>

`FILE: tests/test_math.py`

```python
import pytest

def add(a: int, b: int) -> int:
    return a + b

@pytest.mark.parametrize("a,b,expected", [
    (1, 2, 3),
    (0, 0, 0),
    (-1, 1, 0),
    (100, 200, 300),
])
def test_add(a, b, expected):
    assert add(a, b) == expected
```

```powershell
uv run pytest tests/test_math.py -v
```

</details>

#### Exercise F3 — Run with coverage and read the report  (time-box: 5 minutes)

Generate a coverage report and identify uncovered lines.

<details><summary>Hint 1 — direction</summary>Run `uv run pytest --cov=src --cov-report=term-missing`.</details>
<details><summary>Hint 2 — specific approach</summary>Look for "Missing" lines in the output.</details>
<details><summary>Full solution</summary>

```powershell
uv add --dev pytest-cov
uv run pytest --cov=src --cov-report=term-missing
```

The output shows each file with coverage % and line numbers not executed.

</details>

### Recall set (Part F)

| Interval | Question |
|---|---|
| 5 min | What command runs pytest with verbose output? |
| 5 hr | How do you parametrize a test with multiple inputs? |
| 5 day | What does `--cov-report=term-missing` show? |
| 5 week | Name two pytest conventions for test discovery. |
| 5 month | Why separate unit, integration, and e2e test suites? |

### Active recall — Part F

Answer with the book closed.

**Basic (5)**
1. What does `uv add --dev pytest` do?
2. What does `uv run pytest -v` do?
3. What does `@pytest.mark.parametrize` do?
4. What does `--cov=src` do?
5. What does `--cov-fail-under=80` do?

**Conceptual (5)**
6. Why use `uv run pytest` instead of `pytest` directly?
7. What is the difference between unit and integration tests?
8. Why use `pytest-mock`?
9. What does 80% coverage mean?
10. Why parametrize tests?

**Coding (3)**
11. Write a test function that checks `add(2, 3) == 5`.
12. Write a parametrized test for a `multiply` function.
13. Write the command to run tests with coverage and fail under 80%.

**Real-world scenario (2)**
14. A test fails intermittently. How do you debug?
15. Coverage is 75% but `--cov-fail-under=80`. What do you do?

**Explain it to a child (1)**
16. How would you explain automated testing to a 10-year-old?

---

## Part G — Code Quality — Ruff

Ruff is a fast Python linter and formatter (written in Rust). It replaces `flake8`, `black`, `isort`, `pylint`, and more — in one tool.

### Why Ruff?

| Tool it replaces | What Ruff does |
|---|---|
| `black` | Formatting (`ruff format`) |
| `isort` | Import sorting (built into format) |
| `flake8` | Linting (`ruff check`) |
| `pylint` | Linting + type hints (`ruff check`) |
| `pyupgrade` | Syntax upgrades (`ruff check --fix`) |

**Analogy:** Ruff is a Swiss Army knife for code quality — one tool, one config, one fast pass over your codebase.

### Install Ruff

```powershell
uv add --dev ruff
```

**Verify:**

```powershell
uv run ruff --version
```

Expected: `ruff 0.x.x` (or newer).

### Shell variants

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Add Ruff | `uv add --dev ruff` | `uv add --dev ruff` | `uv add --dev ruff` |
| Check (lint) | `uv run ruff check` | `uv run ruff check` | `uv run ruff check` |
| Auto-fix | `uv run ruff check --fix` | `uv run ruff check --fix` | `uv run ruff check --fix` |
| Format | `uv run ruff format` | `uv run ruff format` | `uv run ruff format` |
| Check + format | `uv run ruff check --fix && uv run ruff format` | `uv run ruff check --fix && uv run ruff format` | `uv run ruff check --fix && uv run ruff format` |

### Configure Ruff in `pyproject.toml`

Add this section:

```toml
[tool.ruff]
line-length = 100
target-version = "py312"
extend-select = ["I", "UP", "ANN", "ARG", "B", "C4", "DTZ", "E", "EM", "F", "ISC", "N", "PD", "PGH", "PIE", "PL", "PT", "PTH", "PYI", "Q", "RSE", "RET", "S", "SIM", "T10", "T20", "TCH", "TRY", "TD", "W"]
ignore = ["E501", "ANN101", "ANN102", "ANN201", "ANN202", "ARG001", "ARG002", "B008", "C901", "DTZ001", "PD013", "PLR2004", "PTH118", "PTH123", "RUF012", "S101", "T201", "TRY003", "UP007"]
per-file-ignores = { "tests/*" = ["S101", "PTH118", "PTH123", "ARG001", "ARG002"] }

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
skip-magic-trailing-comma = true

[tool.ruff.lint.isort]
known-first-party = ["src"]
```

> **Note:** This config is opinionated for production. Adjust `ignore` as needed; the goal is zero warnings on `ruff check`.

### Run Ruff

```powershell
uv run ruff check
uv run ruff format
```

Or combined (CI pattern):

```powershell
uv run ruff check --fix && uv run ruff format --check
```

### Mermaid: Ruff workflow

```mermaid
flowchart TD
    A[Write code] --> B[uv run ruff check]
    B --> C{Errors?}
    C -- Yes --> D[uv run ruff check --fix]
    D --> E[Review auto-fixes]
    E --> B
    C -- No --> F[uv run ruff format --check]
    F --> G{Format OK?}
    G -- No --> H[uv run ruff format]
    H --> F
    G -- Yes --> I[Ready for commit]
```

### Production considerations

- Run `ruff check --fix && ruff format --check` in **pre-commit hooks** and **CI**.
- Pin Ruff version in `pyproject.toml` (`tool.ruff.version`) for reproducible builds.
- Use `ruff check --output-format=github` for CI annotations.
- Configure `per-file-ignores` for test files (e.g., allow `S101` assert in tests).

### Security notes

- Ruff does not execute your code — it only statically analyzes. Safe to run on untrusted code.
- Keep Ruff updated: `uv add --dev ruff@latest` periodically.
- Do not disable security rules (`S` codes) without justification; document exceptions.

### Exercises (Part G)

#### Exercise G1 — Add Ruff and run a clean check  (time-box: 5 minutes)

Add Ruff, run `ruff check`, and confirm zero errors.

<details><summary>Hint 1 — direction</summary>Run `uv add --dev ruff`, then `uv run ruff check`.</details>
<details><summary>Hint 2 — specific approach</summary>If errors appear, run `uv run ruff check --fix`.</details>
<details><summary>Full solution</summary>

```powershell
uv add --dev ruff
uv run ruff check
```

Expected: `All checks passed!` (or auto-fixable issues shown).

</details>

#### Exercise G2 — Format code with Ruff  (time-box: 3 minutes)

Run the formatter and verify no changes needed.

<details><summary>Hint 1 — direction</summary>Run `uv run ruff format`.</details>
<details><summary>Hint 2 — specific approach</summary>If files are reformatted, run again to confirm idempotency.</details>
<details><summary>Full solution</summary>

```powershell
uv run ruff format
uv run ruff format --check
```

Second run should show `0 files reformatted, 0 files would be reformatted`.

</details>

#### Exercise G3 — Add Ruff config to pyproject.toml  (time-box: 5 minutes)

Paste the recommended config, run check, and verify clean.

<details><summary>Hint 1 — direction</summary>Edit `pyproject.toml`, add `[tool.ruff]` section, save, then re-run.</details>
<details><summary>Hint 2 — specific approach</summary>Use the config block from this Part; adjust ignores if needed.</details>
<details><summary>Full solution</summary>

Add the `[tool.ruff]` block to `pyproject.toml`, then:

```powershell
uv run ruff check
uv run ruff format --check
```

</details>

### Recall set (Part G)

| Interval | Question |
|---|---|
| 5 min | What command auto-fixes lint errors? |
| 5 hr | Which config key sets line length? |
| 5 day | What does `ruff format --check` do? |
| 5 week | Name three tools Ruff replaces. |
| 5 month | Why pin Ruff version in pyproject.toml? |

### Active recall — Part G

Answer with the book closed.

**Basic (5)**
1. What does `uv add --dev ruff` do?
2. What does `uv run ruff check` do?
3. What does `uv run ruff check --fix` do?
4. What does `uv run ruff format` do?
5. What does `ruff format --check` do?

**Conceptual (5)**
6. Why use Ruff instead of separate tools?
7. What is the difference between linting and formatting?
8. Why pin Ruff version in `pyproject.toml`?
9. Why run Ruff in pre-commit and CI?
10. What does `per-file-ignores` do?

**Coding (3)**
11. Write the command to add Ruff and run a clean check.
12. Write the `pyproject.toml` config to set line length to 100.
13. Write the command to check and format in one pipeline.

**Real-world scenario (2)**
14. Ruff suggests a fix you disagree with. What do you do?
15. A legacy file has 200 lint errors. Strategy?

**Explain it to a child (1)**
16. How would you explain a linter to a 10-year-old?

---

## Part H — Static Typing — mypy

`mypy` is a static type checker for Python. It catches bugs before runtime by analyzing type annotations.

### Why mypy?

| Benefit | Example |
|---|---|
| Catch `None` errors | `def foo(x: int) -> int: ...; foo(None)` → error |
| Refactor safely | Change a function signature; mypy finds all call sites |
| Document intent | Types serve as executable documentation |
| IDE support | VS Code + Pylance uses mypy for inline errors |

**Analogy:** mypy is a spell-checker for types — it reads your code without running it and flags mismatches between what you declared and what you used.

### Install mypy

```powershell
uv add --dev mypy
```

**Verify:**

```powershell
uv run mypy --version
```

Expected: `mypy 1.x.x` (or newer).

### Shell variants

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Add mypy | `uv add --dev mypy` | `uv add --dev mypy` | `uv add --dev mypy` |
| Check all | `uv run mypy .` | `uv run mypy .` | `uv run mypy .` |
| Check specific | `uv run mypy src/module.py` | `uv run mypy src/module.py` | `uv run mypy src/module.py` |
| Strict mode | `uv run mypy --strict .` | `uv run mypy --strict .` | `uv run mypy --strict .` |
| Install stubs | `uv add --dev types-requests` | `uv add --dev types-requests` | `uv add --dev types-requests` |

### Configure mypy in `pyproject.toml`

Add this section:

```toml
[tool.mypy]
python_version = "3.12"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
no_implicit_optional = true
strict_optional = true
show_error_codes = true
pretty = true

[[tool.mypy.overrides]]
module = ["tests.*"]
disallow_untyped_defs = false
check_untyped_defs = false
```

### Run mypy

```powershell
uv run mypy .
```

**Start lenient:** Remove `disallow_untyped_defs = true` initially; add it after the codebase is typed.

### Mermaid: mypy workflow

```mermaid
flowchart TD
    A[Add type hints] --> B[uv run mypy .]
    B --> C{Errors?}
    C -- Yes --> D[Read error codes]
    D --> E[Fix types or add ignores]
    E --> B
    C -- No --> F[Clean!]
    F --> G[Enable stricter flags]
    G --> B
```

### Production considerations

- Run mypy in **CI on every PR**; fail the build on errors.
- Use `--strict` for new projects; migrate existing code incrementally.
- Install stub packages for dependencies: `types-requests`, `types-pyyaml`, `types-toml`, etc.
- Use `# type: ignore[code]` with specific error codes, not bare ignores.
- Configure `mypy-daemon` (`dmypy`) for faster incremental checks in large codebases.

### Security notes

- mypy does not execute code — safe on untrusted input.
- Type hints do not enforce runtime behavior; use `pydantic` for runtime validation.
- Do not silence security-relevant errors (e.g., `arg-type` on untrusted input) without review.

### Exercises (Part H)

#### Exercise H1 — Add mypy and run a clean check  (time-box: 5 minutes)

Add mypy, run it, and confirm zero errors.

<details><summary>Hint 1 — direction</summary>Run `uv add --dev mypy`, then `uv run mypy .`.</details>
<details><summary>Hint 2 — specific approach</summary>If errors appear, add type hints or use `# type: ignore[code]`.</details>
<details><summary>Full solution</summary>

```powershell
uv add --dev mypy
uv run mypy .
```

Expected: `Success: no issues found in X source files`.

</details>

#### Exercise H2 — Fix a type error  (time-box: 5 minutes)

Create a function with a type error, run mypy, fix it.

<details><summary>Hint 1 — direction</summary>Write `def greet(name: str) -> str: return "Hello, " + 123`, run mypy, fix the return.</details>
<details><summary>Hint 2 — specific approach</summary>Change `123` to `str(123)` or fix the logic.</details>
<details><summary>Full solution</summary>

`FILE: tests/test_types.py`

```python
def greet(name: str) -> str:
    return "Hello, " + name  # Fixed: was + 123
```

```powershell
uv run mypy tests/test_types.py
```

</details>

#### Exercise H3 — Enable strict mode  (time-box: 5 minutes)

Add `strict = true` to mypy config and see what breaks.

<details><summary>Hint 1 — direction</summary>Edit `pyproject.toml`, add `strict = true` under `[tool.mypy]`, re-run.</details>
<details><summary>Hint 2 — specific approach</summary>Fix each error; use `# type: ignore[code]` sparingly.</details>
<details><summary>Full solution</summary>

```toml
[tool.mypy]
strict = true
```

```powershell
uv run mypy .
```

</details>

### Recall set (Part H)

| Interval | Question |
|---|---|
| 5 min | What command runs mypy on the whole project? |
| 5 hr | What does `disallow_untyped_defs = true` do? |
| 5 day | How do you install stubs for a third-party library? |
| 5 week | What is the difference between mypy and Pydantic? |
| 5 month | Why use `# type: ignore[code]` instead of bare ignore? |

### Active recall — Part H

Answer with the book closed.

**Basic (5)**
1. What does `uv add --dev mypy` do?
2. What does `uv run mypy .` do?
3. What does `uv run mypy --strict .` do?
4. What does `uv add --dev types-requests` do?
5. What does `# type: ignore[code]` do?

**Conceptual (5)**
6. What is the difference between mypy and Pydantic?
7. Why use `--strict` for new projects?
8. What are stub packages?
9. Why use specific error codes in `# type: ignore`?
10. What is `dmypy`?

**Coding (3)**
11. Write a function with type hints that mypy would accept.
12. Write the `pyproject.toml` config to enable strict mode.
13. Write the command to install stubs for `requests`.

**Real-world scenario (2)**
14. Mypy reports an error on third-party code. Fix?
15. You're adding types to a large legacy codebase. Strategy?

**Explain it to a child (1)**
16. How would you explain static typing to a 10-year-old?

---

## Exercises

Do each exercise before opening any hint. The hint ladder guides you step by step; the full solution is at the end.

### Exercise 1 — Find your location  (time-box: 2 minutes)

Open PowerShell and print your current folder.

<details><summary>Hint 1 — direction</summary>Use a command that prints the working directory.</details>
<details><summary>Hint 2 — specific approach</summary>In PowerShell, the command is `pwd`.</details>
<details><summary>Full solution</summary>

```powershell
pwd
```

You should see a path such as `C:\Users\<your-name>`.

</details>

### Exercise 2 — Create and navigate a folder  (time-box: 3 minutes)

Create a folder named `practice`, enter it, list its contents, then go back up one level.

<details><summary>Hint 1 — direction</summary>You need `mkdir`, `cd`, `ls`, and `cd ..`.</details>
<details><summary>Hint 2 — specific approach</summary>Create the folder in your user profile, `cd` into it, list, then go up.</details>
<details><summary>Full solution</summary>

```powershell
cd C:\Users\<your-name>
mkdir practice
cd practice
ls
cd ..
pwd
```

`ls` will be empty because the folder is new. `pwd` should show the parent folder.

</details>

### Exercise 3 — Check your versions  (time-box: 2 minutes)

Show the versions of Python, uv, and Git.

<details><summary>Hint 1 — direction</summary>Each tool has a `--version` flag.</details>
<details><summary>Hint 2 — specific approach</summary>Run `py --version`, `uv --version`, and `git --version`.</details>
<details><summary>Full solution</summary>

```powershell
py --version
uv --version
git --version
```

Expected: Python 3.12+, a uv version, and a Git version.

</details>

### Exercise 4 — Show your Git identity  (time-box: 2 minutes)

Show the name and email Git will use for commits.

<details><summary>Hint 1 — direction</summary>Use `git config --global` to read the values.</details>
<details><summary>Hint 2 — specific approach</summary>Run `git config --global user.name` and `git config --global user.email`.</details>
<details><summary>Full solution</summary>

```powershell
git config --global user.name
git config --global user.email
```

If either is empty, set it:

```powershell
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

</details>

### Exercise 5 — Verify VS Code extensions  (time-box: 2 minutes)

List your installed VS Code extensions and confirm the Python extension is present.

<details><summary>Hint 1 — direction</summary>Use `code --list-extensions`.</details>
<details><summary>Hint 2 — specific approach</summary>Filter the output for `python` using `Select-String`.</details>
<details><summary>Full solution</summary>

```powershell
code --list-extensions
```

Look for `ms-python.python`. You can filter with:

```powershell
code --list-extensions | Select-String python
```

</details>

### Exercise 6 — Explain image vs container  (time-box: 3 minutes)

Run the Docker hello-world example and explain the difference between the image and the container.

<details><summary>Hint 1 — direction</summary>Run `docker run hello-world` and observe what happens.</details>
<details><summary>Hint 2 — specific approach</summary>The image is downloaded first; then a container is created from it and runs.</details>
<details><summary>Full solution</summary>

```powershell
docker run hello-world
```

- The **image** is the downloaded recipe: `hello-world`.
- The **container** is the running instance created from that image. It printed the message and exited.

</details>

### Exercise 7 — Query PostgreSQL  (time-box: 5 minutes)

Start the database, connect with `psql`, and run `SELECT current_database();`.

<details><summary>Hint 1 — direction</summary>You need the `docker-compose.yml` file, then `docker compose up -d`, then `psql`.</details>
<details><summary>Hint 2 — specific approach</summary>Change to the `backend-journey` folder, start the database, then connect with `docker compose exec db psql -U app -d app`.</details>
<details><summary>Full solution</summary>

```powershell
cd C:\Users\<your-name>\projects\backend-journey
docker compose up -d
docker compose exec db psql -U app -d app
```

Inside `psql`:

```sql
SELECT current_database();
\q
```

Expected output includes `app`.

</details>

### Exercise 8 — Run a Python file with uv  (time-box: 3 minutes)

Create `hello.py` that prints your name, then run it with `uv`.

<details><summary>Hint 1 — direction</summary>Create a `.py` file with a `print()` statement, then run it with `uv run python`.</details>
<details><summary>Hint 2 — specific approach</summary>Write `print("Hello, my name is <your-name>.")` to `hello.py`, then run `uv run python hello.py`.</details>
<details><summary>Full solution</summary>

`FILE: hello.py`

```python
print("Hello, my name is <your-name>.")
```

Run:

```powershell
uv run python hello.py
```

Expected: `Hello, my name is <your-name>.`

</details>

### Exercise 9 — Serve a folder  (time-box: 3 minutes)

Start a local web server on port 8001 and open it in the browser.

<details><summary>Hint 1 — direction</summary>Use Python’s built-in `http.server` module.</details>
<details><summary>Hint 2 — specific approach</summary>Run `uv run python -m http.server 8001`, then open `http://127.0.0.1:8001/` in the browser.</details>
<details><summary>Full solution</summary>

```powershell
uv run python -m http.server 8001
```

Open `http://127.0.0.1:8001/` in the browser. Stop the server with `Ctrl+C`.

</details>

### Exercise 10 — Explain PATH  (time-box: 3 minutes)

In your own words, explain what PATH is and why a command can be "not recognized" even after installation.

<details><summary>Hint 1 — direction</summary>Think about how Windows finds executables when you type a command.</details>
<details><summary>Hint 2 — specific approach</summary>PATH is an environment variable containing a list of directories. Windows searches them in order.</details>
<details><summary>Full solution</summary>

PATH is a list of folders Windows searches when you type a command. If the folder containing the program is not in PATH, Windows cannot find it. Closing and reopening the terminal refreshes PATH. You can also add the folder manually.

</details>

---

## Active recall

Answer from memory before opening each answer.

<details>
<summary>1. What is the difference between `python` and `py`?</summary>

`py` is the Windows Python launcher. It finds installed Python versions. `python` is the interpreter that is first on PATH, and on Windows it can be intercepted by the Microsoft Store alias.

</details>

<details>
<summary>2. What does `uv run` do?</summary>

It runs a command inside the project’s virtual environment. It creates or syncs `.venv` first, so the command uses the project’s Python and dependencies.

</details>

<details>
<summary>3. What is a virtual environment?</summary>

A private folder of Python packages for one project. It prevents dependency conflicts between projects.

</details>

<details>
<summary>4. What is the difference between a Docker image and a container?</summary>

An image is a read-only recipe. A container is a running instance of that image.

</details>

<details>
<summary>5. What does `"5433:5432"` mean in Docker Compose?</summary>

It maps port `5433` on your computer (the host) to port `5432` inside the container. We use `5433` on the host to avoid conflicting with a native PostgreSQL server.

</details>

<details>
<summary>6. What is `psql`?</summary>

The command-line client for PostgreSQL. You use it to connect to a database and run SQL or `psql` meta-commands such as `\dt`.

</details>

<details>
<summary>7. Why use `curl.exe` instead of `curl` in PowerShell?</summary>

PowerShell aliases `curl` to `Invoke-WebRequest`, which has different syntax and output. `curl.exe` runs the real curl program.

</details>

<details>
<summary>8. Why should you not commit `.venv` or `.env`?</summary>

`.venv` is a local, machine-specific environment and is large. `.env` contains secrets. Both should be ignored by Git. Part 2 adds a `.gitignore` that ignores `.venv` and `.env`.

</details>

<details>
<summary>9. What does `uv run pytest --cov=src` do?</summary>

Runs all tests and reports code coverage for the `src` package, showing which lines are executed and which are missed.

</details>

<details>
<summary>10. What does `ruff check --fix` do?</summary>

Automatically fixes lint errors that Ruff can safely correct (e.g., unused imports, formatting issues).

</details>

<details>
<summary>11. What does `mypy --strict` enable?</summary>

Enables all strict type-checking flags: disallows untyped definitions, requires return types, checks `Optional` handling, and more.

</details>

<details>
<summary>12. Why install `types-requests` for mypy?</summary>

Third-party libraries often lack inline type hints. Stub packages provide those hints so mypy can check your usage of them.

</details>

---

## Spaced repetition

| When | What to do |
|---|---|
| Today | Finish the setup and fill in the final checklist. |
| Day +1 | Run the final verification table again from memory. |
| Day +3 | Explain PATH, virtual environment, image, and container without notes. |
| Day +7 | Delete `hello-backend` and recreate it from scratch with `uv`. |
| Day +14 | Start PostgreSQL, connect with `psql`, and run three queries without notes. |
| Day +21 | Write a parametrized pytest test, run with coverage, fix Ruff errors, run mypy. |
| Day +30 | Teach the setup to another beginner. |

---

## Flashcards

Deck export: [`book/revision/00-03-foundations.tsv`](revision/00-03-foundations.tsv), cards `00-001` to `00-021`.

| # | Front | Back |
|---|---|---|
| 1 | What is `PATH`? | A list of folders the shell searches when you type a command. |
| 2 | What is a virtual environment? | A private folder of packages for one project, isolated from other projects. |
| 3 | Why use `uv`? | It is a fast Python package and environment manager that also writes a lockfile. |
| 4 | What does `uv sync` do? | Installs exactly the dependency versions recorded in the lockfile. |
| 5 | Why keep a lockfile? | It makes installs reproducible across machines and deployments. |
| 6 | Docker image vs container? | An image is a read-only recipe; a container is a running instance of that image. |
| 7 | What does `docker compose up -d` do? | Starts the services defined in the Compose file in the background. |
| 8 | What does `docker compose down -v` remove? | Containers, the network, and named volumes, including database data. |
| 9 | What is port `5432` usually used for? | The PostgreSQL database server. |
| 10 | What is an environment variable? | A named value a program reads at runtime, often for configuration or secrets. |
| 11 | What is the PostgreSQL superuser? | The all-powerful default admin account; do not use it for the application. |
| 12 | Why type `curl.exe` on Windows? | PowerShell aliases `curl` to `Invoke-WebRequest`, so `curl.exe` runs the real curl client. |
| 13 | What command runs pytest with verbose output? | `uv run pytest -v` |
| 14 | How do you parametrize a test with multiple inputs? | Use `@pytest.mark.parametrize("a,b,expected", [(1,2,3), ...])` |
| 15 | What does `--cov-report=term-missing` show? | Lines not covered by tests, with line numbers. |
| 16 | What command auto-fixes lint errors with Ruff? | `uv run ruff check --fix` |
| 17 | What does `ruff format --check` do? | Checks formatting without changing files; exits non-zero if changes needed. |
| 18 | What does `disallow_untyped_defs = true` do in mypy? | Requires all functions to have type annotations. |
| 19 | How do you install stubs for a third-party library? | `uv add --dev types-<package>` (e.g., `types-requests`) |
| 20 | What is the difference between mypy and Pydantic? | mypy = static type checking (no runtime); Pydantic = runtime validation + parsing. |
| 21 | Why use `# type: ignore[code]` instead of bare ignore? | Targets a specific error code; prevents silencing unrelated errors accidentally. |

## Quick reference

### Terminal

| Command | What it does |
|---|---|
| `pwd` | Print current folder |
| `ls` | List files |
| `cd folder` | Enter a folder |
| `cd ..` | Go up one folder |
| `mkdir name` | Create a folder |
| `Ctrl+C` | Stop the running command |

### Python and uv

| Command | What it does |
|---|---|
| `py --version` | Show Python version |
| `uv --version` | Show uv version |
| `uv init project` | Create a project |
| `uv add package` | Add a dependency |
| `uv run python file.py` | Run a file inside the project environment |
| `uv sync` | Install exactly what the lockfile says |

### Git

| Command | What it does |
|---|---|
| `git --version` | Show Git version |
| `git config --global user.name "Name"` | Set your commit name |
| `git config --global user.email "email"` | Set your commit email |
| `git config --global --list` | Show global config |
| `git init` | Start a repository |
| `git status` | Show changed files |

### Docker and PostgreSQL

| Command | What it does |
|---|---|
| `docker --version` | Show Docker version |
| `docker compose version` | Show Compose version |
| `docker run hello-world` | Verify Docker |
| `docker compose up -d` | Start services in the background |
| `docker compose ps` | Show service status |
| `docker compose logs db` | Show database logs |
| `docker compose exec db psql -U app -d app` | Open `psql` in the database container |
| `docker compose stop` | Stop services |
| `docker compose down` | Remove containers and network |
| `docker compose down -v` | Remove containers and data (danger) |

### psql

| Command | What it does |
|---|---|
| `SELECT version();` | Show PostgreSQL version |
| `SELECT current_database(), current_user;` | Show current database and user |
| `\l` | List databases |
| `\dt` | List tables |
| `\d table` | Describe a table |
| `\q` | Quit |

### curl

| Command | What it does |
|---|---|
| `curl.exe --version` | Show curl version |
| `curl.exe -I https://example.com` | Fetch response headers |

### pytest

| Command | What it does |
|---|---|
| `uv add --dev pytest pytest-cov pytest-mock` | Install pytest and plugins |
| `uv run pytest` | Run all tests |
| `uv run pytest -v` | Verbose output |
| `uv run pytest tests/test_foo.py::test_bar` | Run specific test |
| `uv run pytest --cov=src` | Run with coverage |
| `uv run pytest --cov-fail-under=80` | Fail if coverage < 80% |

### Ruff

| Command | What it does |
|---|---|
| `uv add --dev ruff` | Install Ruff |
| `uv run ruff check` | Lint (check for errors) |
| `uv run ruff check --fix` | Auto-fix lint errors |
| `uv run ruff format` | Format code |
| `uv run ruff format --check` | Check formatting only |

### mypy

| Command | What it does |
|---|---|
| `uv add --dev mypy` | Install mypy |
| `uv run mypy .` | Type-check entire project |
| `uv run mypy --strict .` | Strict mode |
| `uv add --dev types-requests` | Install stubs for requests |

---

## Security habits from day one

- Never commit `.env` files.
- Never paste tokens, passwords, or private keys into chat or a README.
- Use `app` / `app` only for local learning.
- Download installers from official sources.
- Keep Docker Desktop and dependencies updated.
- Treat database dumps and logs as sensitive.
- Never commit test files containing real secrets (API keys, DB passwords).
- Use `.env.test` for test config; add to `.gitignore`.
- Mock external HTTP calls in tests — don't hit real APIs in CI.
- Do not disable Ruff security rules (`S` codes) without justification.
- Do not silence mypy security-relevant errors (e.g., `arg-type` on untrusted input) without review.

---

## macOS and Linux notes

The course is Windows-first, but the concepts are the same.

| Tool | macOS | Ubuntu/Debian |
|---|---|---|
| Python | `brew install python@3.12` | `sudo apt install python3.12` |
| uv | `curl -LsSf https://astral.sh/uv/install.sh \| sh` | Same |
| Git | `brew install git` | `sudo apt install git` |
| VS Code | Download from `code.visualstudio.com` | Download `.deb` or use the repository |
| Docker | Docker Desktop for Mac | Docker Engine or Docker Desktop |
| PostgreSQL | `brew install postgresql@16` | `sudo apt install postgresql` |
| curl | Usually preinstalled | Usually preinstalled |
| pytest | `uv add --dev pytest` | `uv add --dev pytest` |
| Ruff | `uv add --dev ruff` | `uv add --dev ruff` |
| mypy | `uv add --dev mypy` | `uv add --dev mypy` |

Paths differ: use `~` for your home folder. Activation uses `source .venv/bin/activate`.

---

## When to use / when not to

| Decision | Use it when | Avoid it when |
|---|---|---|
| **PowerShell** | Daily Windows development, Windows-specific tasks | Cross-platform scripts meant for Linux/macOS |
| **Git Bash** | Running Linux-style commands on Windows | Windows-specific APIs, COM, WMI |
| **CMD** | Legacy scripts, simple commands | Any modern development |
| **uv** | All Python package/environment management | You're forced to use pip/venv by policy |
| **Docker Desktop** | Local databases, containers, matching prod | Production deployments (use Docker Engine) |
| **PostgreSQL in Docker** | Local dev, CI, ephemeral environments | Production data (use managed PG) |
| **`py` launcher** | Multiple Python versions on Windows | Linux/macOS (use `python3` directly) |
| **VS Code** | Primary editor for this course | You prefer another editor |

## What just happened

You built a complete Windows backend development environment:

- Configured **PowerShell** as your daily driver with Git Bash for Linux-style commands.
- Installed **Python 3.12+** via `py` launcher and **uv** for fast, reproducible dependency management.
- Set up **Git** with your identity and **GitHub CLI** for authenticated operations.
- Installed **VS Code** with extensions for Python, Docker, Git, and PostgreSQL.
- Started **Docker Desktop** (WSL2 backend) and ran **PostgreSQL 16** in a container.
- Created the **`backend-journey`** workspace and ran your first Python program via `uv`.
- Verified **pytest**, **Ruff**, and **mypy** are ready for testing, linting, and type-checking.
- Connected to PostgreSQL with **`psql`** and ran a real SQL query.

The key lesson: **a verified toolchain prevents hours of "it works on my machine" debugging**. Every tool here has a `RUN IN` / `EXPECTED` pair — if your output differs, stop and fix it before continuing.

## Further resources

| Resource | What it teaches | Difficulty | Tags |
|---|---|---|---|
| [MDN — Command line crash course](https://developer.mozilla.org/en-US/docs/Learn/Tools_and_testing/Understanding_client-side_tools/Command_line) | Terminal basics beyond the five commands | Beginner | terminal, fundamentals |
| [uv documentation](https://docs.astral.sh/uv/) | Projects, dependencies, lockfiles, and tools | Beginner–Intermediate | python, packaging |
| [Docker — Get started](https://docs.docker.com/get-started/) | Images, containers, and Compose | Beginner | docker, containers |
| [PostgreSQL Tutorial](https://www.postgresql.org/docs/current/tutorial.html) | The database you will use all course | Beginner | postgresql, sql |
| [GitHub — Authentication](https://docs.github.com/en/authentication) | PATs, SSH keys, and account security | Intermediate | git, security |
| [The Twelve-Factor App](https://12factor.net/) | Config, dependencies, and deployable services | Intermediate | architecture, production |
| [pytest documentation](https://docs.pytest.org/) | Fixtures, parametrization, plugins, and best practices | Beginner–Intermediate | testing, python |
| [Ruff documentation](https://docs.astral.sh/ruff/) | Linting, formatting, configuration, and CI integration | Beginner | linting, python |
| [mypy documentation](https://mypy.readthedocs.io/) | Static typing, gradual typing, and stub packages | Intermediate | typing, python |

## What to do next

You now have a working environment. Keep the `backend-journey` folder open.

Next chapter: [01 Web Fundamentals](01-web-fundamentals.md) — how the internet, DNS, HTTP, and REST actually work, with hands-on `curl` exercises.

If you want the roadmap view, read [Part 1 of the roadmap](../Python-Backend-Engineering-90-Days.md#part-1-web-fundamentals).
