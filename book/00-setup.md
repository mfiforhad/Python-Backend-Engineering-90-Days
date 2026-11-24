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
- `FILE:` means create or edit a file in VS Code.
- `EXPECTED:` means sample output. Your version numbers may differ.
- `CHECKPOINT:` means stop and verify before continuing.
- Replace placeholders such as `<your-name>` and `<your-email>`. Do not type the angle brackets.
- Do not copy the `PS C:\...>` prompt. Copy only the command.
- Run commands from the folder named in the step.

> **Copy-paste rule:** If a command fails, do not paste a different command you found online. Read the error, check the **Common errors** section, and fix one thing at a time.

---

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

### A.3 List files: `ls`

`RUN IN: PowerShell`

```powershell
ls
```

`EXPECTED:` a list of folders such as `Desktop`, `Documents`, and `Downloads`.

`ls` is short for “list.” In PowerShell it is an alias for `Get-ChildItem`.

### A.4 Move between folders: `cd`

`RUN IN: PowerShell`

```powershell
cd Documents
pwd
```

`EXPECTED:` a path ending in `\Documents`.

To go up one folder:

```powershell
cd ..
pwd
```

To go to the root of the current drive:

```powershell
cd \
pwd
```

`cd` means “change directory.”

> **Paths with spaces:** wrap the path in quotes. Example: `cd "My Projects"`.

### A.5 Create a folder: `mkdir`

`RUN IN: PowerShell`

```powershell
cd C:\Users\<your-name>
mkdir practice
cd practice
pwd
```

`EXPECTED:` a path ending in `\practice`.

`mkdir` means “make directory.”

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

---

## Part B — Install the tools

### B.1 Check `winget`

`winget` is the Windows package manager. It installs software from the command line.

`RUN IN: PowerShell`

```powershell
winget --version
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

Close and reopen PowerShell.

#### Verify Git

`RUN IN: PowerShell`

```powershell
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

Close and reopen PowerShell.

`RUN IN: PowerShell`

```powershell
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

Close and reopen PowerShell.

#### Verify VS Code

`RUN IN: PowerShell`

```powershell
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

`EXPECTED:` something like:

```text
curl 8.14.1 (x86_64-w64-mingw32) libcurl/8.14.1 ...
```

Test a real request:

```powershell
curl.exe -I https://example.com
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

`EXPECTED:` a path ending in `\projects\backend-journey`.

### C.3 Open the workspace in VS Code

`RUN IN: PowerShell`

```powershell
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

---

## Part D — Start PostgreSQL and run a real query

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

`EXPECTED:` the `db` service is `running` and, after a few seconds, `healthy`.

If it says `starting`, wait 10 seconds and run `docker compose ps` again.

Look at the logs:

```powershell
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

Start it again:

```powershell
docker compose start
```

Stop and remove the container and network, but keep the named volume:

```powershell
docker compose down
```

Stop and remove everything, including the data:

```powershell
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

---

## Exercises

Do each exercise before opening the solution. The solution is for checking, not for copying first.

### Exercise 1 — Find your location

Open PowerShell and print your current folder.

<details>
<summary>Show solution</summary>

```powershell
pwd
```

You should see a path such as `C:\Users\<your-name>`.

</details>

### Exercise 2 — Create and navigate a folder

Create a folder named `practice`, enter it, list its contents, then go back up one level.

<details>
<summary>Show solution</summary>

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

### Exercise 3 — Check your versions

Show the versions of Python, uv, and Git.

<details>
<summary>Show solution</summary>

```powershell
py --version
uv --version
git --version
```

Expected: Python 3.12+, a uv version, and a Git version.

</details>

### Exercise 4 — Show your Git identity

Show the name and email Git will use for commits.

<details>
<summary>Show solution</summary>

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

### Exercise 5 — Verify VS Code extensions

List your installed VS Code extensions and confirm the Python extension is present.

<details>
<summary>Show solution</summary>

```powershell
code --list-extensions
```

Look for `ms-python.python`. You can filter with:

```powershell
code --list-extensions | Select-String python
```

</details>

### Exercise 6 — Explain image vs container

Run the Docker hello-world example and explain the difference between the image and the container.

<details>
<summary>Show solution</summary>

```powershell
docker run hello-world
```

- The **image** is the downloaded recipe: `hello-world`.
- The **container** is the running instance created from that image. It printed the message and exited.

</details>

### Exercise 7 — Query PostgreSQL

Start the database, connect with `psql`, and run `SELECT current_database();`.

<details>
<summary>Show solution</summary>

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

### Exercise 8 — Run a Python file with uv

Create `hello.py` that prints your name, then run it with `uv`.

<details>
<summary>Show solution</summary>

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

### Exercise 9 — Serve a folder

Start a local web server on port 8001 and open it in the browser.

<details>
<summary>Show solution</summary>

```powershell
uv run python -m http.server 8001
```

Open `http://127.0.0.1:8001/` in the browser. Stop the server with `Ctrl+C`.

</details>

### Exercise 10 — Explain PATH

In your own words, explain what PATH is and why a command can be “not recognized” even after installation.

<details>
<summary>Show solution</summary>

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

---

## Spaced repetition

| When | What to do |
|---|---|
| Today | Finish the setup and fill in the final checklist. |
| Day +1 | Run the final verification table again from memory. |
| Day +3 | Explain PATH, virtual environment, image, and container without notes. |
| Day +7 | Delete `hello-backend` and recreate it from scratch with `uv`. |
| Day +14 | Start PostgreSQL, connect with `psql`, and run three queries without notes. |
| Day +30 | Teach the setup to another beginner. |

---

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

---

## Security habits from day one

- Never commit `.env` files.
- Never paste tokens, passwords, or private keys into chat or a README.
- Use `app` / `app` only for local learning.
- Download installers from official sources.
- Keep Docker Desktop and dependencies updated.
- Treat database dumps and logs as sensitive.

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

Paths differ: use `~` for your home folder. Activation uses `source .venv/bin/activate`.

---

## What to do next

You now have a working environment. Keep the `backend-journey` folder open.

Next chapter: `01-web-fundamentals.md` — how the internet, DNS, HTTP, and REST actually work, with hands-on `curl` exercises.

If you want the roadmap view, read [Part 1 of the roadmap](../Python-Backend-Engineering-90-Days.md#part-1-web-fundamentals).
