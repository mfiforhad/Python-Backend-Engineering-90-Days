# 02a — Linux, WSL2, and Shells

> **You are here:** Stage 1 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals/README.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → **02a Linux, WSL2, and Shells** → [03 SQL & Database Design](03-sql-and-database-design/README.md)
>
> **Roadmap reference:** supporting chapter for [Part 2 — Git, GitHub, and Your First Deployment](../archive/Python-Backend-Engineering-90-Days.md#part-2-git-github-and-your-first-deployment); no separate roadmap part exists.

## What you will build

1. **A WSL2 Ubuntu environment** optimized for Python development.
2. **A management script** (`psql-manager.sh`) to automate database connections.
3. **A cross-shell setup script** that runs on Linux but is triggered from Windows.

## Why it matters

- **WSL2** allows you to build locally in a real Linux environment, ensuring your code behaves identically in production.
- **Bash** is the language of cloud automation (CI/CD, Terraform, Kubernetes).
- **Permissions** are the first line of security; misconfigured ones lead to data leaks.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **WSL2** | Windows Subsystem for Linux 2 — a real Linux kernel in a lightweight VM | Ubuntu on Windows |
| **Hyper-V** | Microsoft's hypervisor that runs the WSL2 VM | The VM host |
| **Bash** | Bourne Again SHell — the standard Linux shell | Your command prompt in WSL |
| **Filesystem hierarchy** | Linux directory tree starting at `/` | `/home/user`, `/etc`, `/var` |
| **Inode** | A data structure describing a file | What `ls -i` shows |
| **Permissions (rwx)** | Read, write, execute bits for user/group/others | `chmod 755 script.sh` |
| **SSH key pair** | Public key (shared) + private key (secret) for authentication | `id_ed25519` / `id_ed25519.pub` |
| **Agent** | `ssh-agent` holds decrypted keys in memory | Avoids re-typing passphrases |
| **Known hosts** | `~/.ssh/known_hosts` — server fingerprints you trust | Prevents MITM attacks |

## Analogies

| Concept | Analogy |
|---|---|
| **WSL2** | A dual-passport system: you live in Windows but carry a Linux passport for server work. |
| **Linux filesystem** | A single tree with `/` as the trunk; every disk and device is a branch. |
| **Permissions** | A building pass: read means look, write means change, execute means enter or run. |
| **Users and groups** | A team badge: your user identity plus the groups that grant shared access. |
| **Process** | A running recipe: the program is the recipe, the process is the cook actively making it. |
| **Signal** | A tap on the shoulder: `SIGTERM` asks politely, `SIGKILL` removes you immediately. |
| **Environment variable** | A sticky note on the shell’s monitor that child programs can read. |
| **Pipe** | A conveyor belt that carries one command’s output into the next command’s input. |
| **SSH key pair** | A padlock you share and the only physical key that opens it, which stays with you. |

## Before you start

You need:

- Completed [00 Setup](00-setup.md) (Docker, Git, Python via uv).
- Windows 10/11 with virtualization enabled in BIOS/UEFI.
- Administrator access on your machine.
- About 2–3 hours.

Verify virtualization:

`RUN IN: PowerShell (Admin)`

```powershell
systeminfo | findstr /C:"Hyper-V"
```

`EXPECTED:` output showing "Hyper-V Requirements: A hypervisor has been detected..." or similar. If not, enable virtualization in BIOS/UEFI.

---

## Part A — WSL2 Architecture

WSL2 is not just a compatibility layer; it is a full Linux kernel running inside a lightweight Hyper-V virtual machine, managed by Windows.

### Installation

RUN IN: PowerShell

```powershell
# PowerShell (Admin)
wsl --install --distribution Ubuntu
```

*Restart your PC.*

### A.0 Shell audit / variants

This chapter uses WSL2 Bash and Windows PowerShell. All WSL commands run inside the Ubuntu shell; PowerShell commands run in Windows.

| Shell | How to run the commands in this chapter |
|---|---|
| **PowerShell (Admin)** | `wsl --install --distribution Ubuntu` |
| **PowerShell (User)** | `wsl` or `wsl -d Ubuntu` to enter Bash |
| **Git Bash / CMD** | `wsl` works identically |
| **Linux / macOS** | Native Bash — skip WSL steps |

### Mermaid: WSL2 Architecture

```mermaid
graph TD
    subgraph Windows
        A[VS Code / Windows Terminal]
        B[Windows Kernel]
    end
    subgraph "WSL2 VM (Hyper-V)"
        C[Linux Kernel]
        D[Ubuntu / Bash]
        E[Python / uv]
    end
    A --> B
    B <--> C
    C <--> D
    D <--> E
```

### Shell variants: Environment

| Shell | Path | Env Vars | Scripting |
|---|---|---|---|
| PowerShell | `C:\path` | `$env:VAR` | `.ps1` |
| Bash (WSL) | `/path` | `$VAR` | `.sh` |

> **Analogy**: WSL2 is like a **dual-passport system**. You live in Windows, but use your "Linux passport" to operate in a high-security server environment where standard tools (and specific Python/Postgres packages) feel right at home.

### Production & Security

- **Production**: Always develop in the Linux filesystem (not `/mnt/c/Users/...`); cross-VM file access is substantially slower, especially for many small files.
- **Security**: WSL2 is isolated; treat the Linux VM as a separate, hardened server instance.

### Checkpoint A

- [ ] WSL2 Ubuntu is installed and boots.
- [ ] `wsl -l -v` shows Ubuntu with VERSION 2.
- [ ] You can open a Bash prompt with `wsl`.
- [ ] You understand the Windows ↔ Linux filesystem boundary.

## Production considerations (Part A)

- Production runs on Linux servers, not WSL. WSL is a local development mirror; keep it on the same Ubuntu LTS release as the servers and pin the version in your notes.
- Provision WSL, packages, and dotfiles with a script or Ansible so a new machine is reproducible, not hand-built.
- Treat the Windows host and the Linux VM as separate machines with separate trust boundaries.

## Security notes (Part A)

- Patch both Windows and the WSL distribution; a stale kernel is still a stale kernel.
- Do not mount secrets, private keys, or production credentials under `/mnt/c`; the Windows filesystem is shared with other Windows processes.
- Do not enable passwordless `sudo` on a shared machine; use a per-user account and document any sudoers change.

### Active recall — Part A

Answer with the book closed.

**Basic (5)**
1. What is WSL2?
2. What hypervisor does WSL2 use?
3. Where is the Linux filesystem in WSL2?
4. What does `wsl -l -v` show?
5. Why develop in `~` instead of `/mnt/c`?

**Conceptual (5)**
6. How does WSL2 differ from WSL1?
7. Why is disk I/O faster in the Linux filesystem?
8. What is the "dual-passport" analogy referring to?
9. Can you access Windows files from WSL2? How?
10. What happens to the WSL2 VM when you shut down Windows?

**Coding (3)**
11. Write the PowerShell command to install Ubuntu WSL2.
12. Write the command to check the WSL version of installed distributions.
13. Write the command to set Ubuntu as the default WSL distribution.

**Real-world scenario (2)**
14. Your `npm install` is slow in WSL2. What's the likely cause?
15. You need to run a Windows executable from inside WSL2. How?

**Explain it to a child (1)**
16. How would you explain WSL2 to a 10-year-old?

---

## Part B — Linux File System & Permissions

Everything in Linux is a file.

### B.1 The filesystem hierarchy

```mermaid
graph TD
    ROOT[/] --> HOME[/home]
    ROOT --> ETC[/etc]
    ROOT --> VAR[/var]
    ROOT --> TMP[/tmp]
    ROOT --> MNT[/mnt]
    HOME --> USER[/home/you]
    MNT --> C[/mnt/c]
    MNT --> D[/mnt/d]
```

| Directory | Purpose |
|---|---|
| `/` | Root of the filesystem |
| `/home/you` | Your personal files (fast, native) |
| `/etc` | System-wide configuration |
| `/var` | Variable data (logs, databases) |
| `/tmp` | Temporary files (cleared on reboot) |
| `/mnt/c` | Windows C: drive (slow, cross-VM) |

### B.2 Permissions

| Mode | Octal | Meaning |
|---|---|---|
| `rwx` | 7 | Read, Write, Execute |
| `rw-` | 6 | Read, Write |
| `r-x` | 5 | Read, Execute |
| `r--` | 4 | Read only |

Three classes: **user** (owner), **group**, **others**.
Example: `rwxr-xr-x` = 755 = owner can do anything, group/others can read/execute.

### B.3 Commands

| Command | WSL2 / Linux | PowerShell |
|---|---|---|
| List with detail | `ls -la` | `ls` / `dir` |
| Change perm | `chmod 755 file.sh` | `icacls` (rarely needed) |
| Ownership | `chown user:group file` | `icacls` |
| Show inode | `ls -i` | N/A |
| Disk usage | `df -h` / `du -sh` | `Get-PSDrive` |

### B.4 Users and groups

Linux identifies you by a numeric user ID (UID) and group ID (GID). Groups grant shared access without sharing passwords.

| Command | What it answers |
|---|---|
| `whoami` | Which user am I? |
| `id` | My UID, GID, and group memberships |
| `groups` | Which groups can I use? |
| `getent passwd "$USER"` | My entry in the user database |
| `getent group sudo` | Who belongs to the `sudo` group? |
| `sudo command` | Run one command with elevated privileges |

Key files: `/etc/passwd` lists users (not passwords), `/etc/group` lists groups, and `/etc/sudoers` controls who may use `sudo`. Prefer adding a user to a group over granting broad `sudo` access. Never edit `/etc/sudoers` directly; use `sudo visudo`, which validates syntax before saving.

### B.5 Processes and signals

A process is a running program with a PID. A signal is a message sent to a process.

| Command | Purpose |
|---|---|
| `ps aux` | Snapshot every process |
| `top` or `htop` | Live process and resource view |
| `pgrep -af python` | Find processes by name |
| `kill -TERM <pid>` | Ask a process to stop gracefully (`SIGTERM`) |
| `kill -KILL <pid>` | Force-stop immediately (`SIGKILL`); last resort |
| `command &` | Start a job in the background |
| `jobs`, `fg`, `bg` | List, foreground, or background shell jobs |
| `nohup command &` | Keep running after the terminal closes |

`SIGTERM` lets a program clean up: close connections, flush logs, finish a transaction. `SIGKILL` cannot be caught, so use it only when graceful shutdown fails. For services managed by `systemd`, use `systemctl status`, `systemctl restart`, and `journalctl -u <service>` instead of killing PIDs by hand.

### B.6 Linux networking basics

| Command | Purpose |
|---|---|
| `ip -br addr` | Show network interfaces and addresses |
| `ss -tulpn` | Show listening TCP/UDP ports and owning processes |
| `curl -I http://localhost:8000` | Inspect an HTTP response |
| `ping -c 3 example.com` | Test basic reachability |
| `getent hosts example.com` | Resolve a hostname via the system resolver |
| `cat /etc/hosts` | Local hostname overrides |

`127.0.0.1` means “this machine only.” `0.0.0.0` means “listen on every interface,” which is what a Docker-published port or a server needs. A service bound to `127.0.0.1` inside a container is not reachable from the host unless the container publishes the port. If a port is already in use, `ss -tulpn` shows which process owns it.

### Production & Security

- **Production**: World-writable files (`chmod 777`) are a critical finding. Never do this.
- **Production**: Run application processes as a non-root user; grant only the group access they need.
- **Security**: Use `chmod 600` for SSH private keys. Use `chmod 700` for `~/.ssh`.
- **Security**: Bind databases and admin services to `127.0.0.1` unless they must be public, and use a firewall for anything exposed.

### Checkpoint B

- [ ] You can navigate to `~/projects` and list files with `ls -la`.
- [ ] You can explain `rwxr-xr-x` (755).
- [ ] You can change a script to executable with `chmod +x`.
- [ ] You know why `~/.ssh/id_ed25519` must be `600`.
- [ ] You can explain the difference between a UID and a GID.
- [ ] You can find a process and stop it gracefully with `SIGTERM`.
- [ ] You can explain why `0.0.0.0` and `127.0.0.1` are different.

## Production considerations (Part B)

- Encode ownership and permissions in infrastructure-as-code or a provisioning script; manual `chmod` does not survive a rebuild.
- Run services as dedicated, unprivileged users, never as `root`, and set a restrictive `umask` in the service unit.
- Use ACLs only when the basic user/group/other model cannot express the rule, and document them.

## Security notes (Part B)

- Least privilege: `600` for private keys and secrets, `700` for private directories, no world-writable files.
- Audit `setuid`/`setgid` binaries and avoid custom ones; they are a common escalation path.
- Remember that `chmod` and `chown` require ownership or root; do not hand out `sudo chmod` as a fix.

### Active recall — Part B

Answer with the book closed.

**Basic (5)**
1. What does `ls -la` show that `ls` doesn't?
2. What does `chmod 755` mean?
3. What does `chown user:group file` do?
4. Where is your home directory in WSL2?
5. What is `/mnt/c`?

**Conceptual (5)**
6. Why are permissions represented as octal numbers?
7. What is the difference between `chmod 644` and `chmod 600`?
8. Why must SSH private keys be `600`?
9. What does the `x` bit mean on a directory vs a file?
10. What is an inode?

**Coding (3)**
11. Write commands: create `script.sh`, make it executable, run it.
12. Write the command to recursively make a directory readable by all but writable only by owner.
13. Write the command to find all files in `~` with permissions `777`.

**Real-world scenario (2)**
14. A teammate commits a file with `777` permissions. What do you do?
15. You get "Permission denied" running a script. Debug steps?

**Explain it to a child (1)**
16. How would you explain file permissions to a 10-year-old?

---

## Part C — SSH Keys

Public key cryptography allows you to authenticate without passwords.

### C.1 Generate and install

1. **Generate**: `ssh-keygen -t ed25519 -C "you@email.com"`
2. **Install**: Copy the content of `~/.ssh/id_ed25519.pub` to GitHub settings (Settings → SSH and GPG keys → New SSH key).

### C.2 Use the agent

RUN IN: WSL2 Ubuntu (Bash)

```bash
# Start agent and add key (run once per session)
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519
```

Add to `~/.bashrc` for persistence:

RUN IN: WSL2 Ubuntu (Bash)

```bash
if [ -z "$SSH_AUTH_SOCK" ]; then
    eval "$(ssh-agent -s)" > /dev/null
    ssh-add ~/.ssh/id_ed25519 2>/dev/null
fi
```

### C.3 Verify

RUN IN: WSL2 Ubuntu (Bash)

```bash
ssh -T git@github.com
```

`EXPECTED:` "Hi username! You've successfully authenticated..."

### Mermaid: SSH Key Flow

```mermaid
sequenceDiagram
    participant You
    participant Agent as ssh-agent
    participant GitHub
    You->>Agent: ssh-add (unlock private key)
    Agent-->>You: Key held in memory
    You->>GitHub: git push (SSH)
    GitHub->>You: Challenge (encrypted with public key)
    You->>Agent: Sign challenge
    Agent-->>You: Signature
    You->>GitHub: Signed challenge
    GitHub-->>You: Access granted
```

> **Analogy**: Your public key is a **padlock** you give to GitHub. Your private key is the **physical key** that stays on your computer. The `ssh-agent` is a **keyring** that holds the key while you're logged in.

### Production & Security

- **Production**: Use **ed25519** keys (not RSA). Rotate keys annually.
- **Security**: Never share your private key. Use a strong passphrase. Enable `ssh-agent` forwarding only for trusted hosts.

### Checkpoint C

- [ ] `~/.ssh/id_ed25519` and `.pub` exist.
- [ ] Public key added to GitHub.
- [ ] `ssh -T git@github.com` succeeds.
- [ ] You can explain the agent's role.

## Production considerations (Part C)

- Provision host keys per environment from config management or short-lived certificates, and keep an inventory with owners and expiry.
- Prefer SSH certificates or hardware-backed keys over long-lived copied keys.
- Disable password authentication on servers and restrict `authorized_keys` entries with `from=` and `command=` where possible.

## Security notes (Part C)

- Generate a passphrase-protected `ed25519` key; never commit or paste the private key.
- Treat a leaked private key as compromised: rotate it, remove it from `authorized_keys`, and check auth logs.
- Do not forward `ssh-agent` to untrusted hosts; an agent socket is a key you cannot see being used.

### Active recall — Part C

Answer with the book closed.

**Basic (5)**
1. What does `ssh-keygen -t ed25519` do?
2. Where does the public key go?
3. Where does the private key stay?
4. What does `ssh-agent` do?
5. What does `ssh -T git@github.com` test?

**Conceptual (5)**
6. Why ed25519 over RSA?
7. What is a MITM attack and how does `known_hosts` prevent it?
8. Why use a passphrase on your private key?
9. What happens if you lose your private key?
10. How does the SSH handshake work?

**Coding (3)**
11. Write the commands to generate a new ed25519 key with a comment.
12. Write the `~/.ssh/config` entry to use a specific key for GitHub.
13. Write the command to copy your public key to clipboard (WSL2: `clip.exe`, Linux: `xclip`).

**Real-world scenario (2)**
14. Your laptop is stolen. What do you do with your SSH keys?
15. CI needs to deploy via SSH. How do you handle the key securely?

**Explain it to a child (1)**
16. How would you explain SSH keys to a 10-year-old?

---

## Part D — Bash Scripting Basics

Automate repetitive tasks with `.sh` scripts.

### D.1 Your first script

RUN IN: WSL2 Ubuntu (Bash)

```bash
#!/usr/bin/env bash
# psql-manager.sh — Connect to the Task API database

set -euo pipefail  # Exit on error, unset var, pipe fail

DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5433}"
DB_USER="${DB_USER:-app}"
DB_NAME="${DB_NAME:-app}"

echo "Connecting to $DB_NAME on $DB_HOST:$DB_PORT as $DB_USER..."
psql "postgresql://$DB_USER@$DB_HOST:$DB_PORT/$DB_NAME"
```

Save as `psql-manager.sh`, then `chmod +x psql-manager.sh`, then `./psql-manager.sh`.

### D.2 Script anatomy

| Line | Purpose |
|---|---|
| `#!/usr/bin/env bash` | Shebang — tells OS how to run it |
| `set -euo pipefail` | Strict mode (best practice) |
| `${VAR:-default}` | Parameter expansion with default |
| `"$@"` | All arguments passed to script |

### D.3 Cross-shell trigger from Windows

Create `run-psql.ps1` in your Windows project:

RUN IN: PowerShell

```powershell
# run-psql.ps1
wsl -d Ubuntu --cd ~/projects/backend-journey ./psql-manager.sh
```

Now run `.\run-psql.ps1` from PowerShell to drop into `psql` inside WSL2.

### D.4 Environment variables and `PATH`

Environment variables are key-value pairs inherited by child processes. They configure behavior without editing code.

RUN IN: WSL2 Ubuntu (Bash)

```bash
export APP_ENV=development
export DATABASE_URL="postgresql://app:app@localhost:5433/app"
printenv APP_ENV
env | grep '^APP_'
```

- `export` makes a variable available to child processes.
- A plain `VAR=value` lasts only for the current shell session unless exported.
- `VAR=value command` applies the variable to one command only.
- `PATH` is a colon-separated list of directories searched for commands. `which python` shows which executable wins.
- Put durable, non-secret settings in `~/.bashrc`; keep secrets in a secret manager or an untracked `.env` file.
- `source ~/.bashrc` reloads the file in the current shell.

Windows shells use different syntax:

| Shell | Read | Set (current session) | Persist |
|---|---|---|---|
| Bash / Git Bash | `$APP_ENV` | `export APP_ENV=dev` | `~/.bashrc` |
| PowerShell | `$env:APP_ENV` | `$env:APP_ENV = "dev"` | `$PROFILE` |
| CMD | `%APP_ENV%` | `set APP_ENV=dev` | `setx APP_ENV dev` |

### D.5 Quoting, line continuation, and path separators

| Shell | Variable | Line continuation | Path separator | Quoting notes |
|---|---|---|---|---|
| Bash / Git Bash | `$VAR` | `\` at end of line | `/` | Single quotes are literal; double quotes allow expansion |
| PowerShell | `$env:VAR` | Backtick `` ` `` at end of line | `\` | Single quotes literal; double quotes expand |
| CMD | `%VAR%` | `^` at end of line | `\` | Double quotes group arguments; expansion still occurs |

Rules that prevent most shell bugs:

- Quote variables: use `"$file"`, not `$file`, so spaces and glob characters stay literal.
- Prefer single quotes when you want no expansion: `grep 'error: [0-9]' log.txt`.
- Use `"$@"` to forward arguments without breaking on spaces.
- Inside WSL, use Linux paths (`/home/you/project`); Windows paths (`C:\Users\...`) need translation or `/mnt/c/Users/...`.
- In PowerShell, `\` is a path separator, not an escape character; use backtick for escaping and continuation.
- Avoid copying commands between shells without translating variables, paths, and quoting.

### D.6 Pipes, redirection, and file descriptors

Every process has three standard streams: stdin (`0`), stdout (`1`), and stderr (`2`).

| Operator | Meaning | Example |
|---|---|---|
| `\|` | Send stdout to another command | `ps aux \| grep python` |
| `>` | Overwrite a file with stdout | `echo hello > out.txt` |
| `>>` | Append stdout to a file | `echo world >> out.txt` |
| `2>` | Redirect stderr | `command 2> error.log` |
| `2>&1` | Send stderr to the same place as stdout | `command > all.log 2>&1` |
| `<` | Read stdin from a file | `psql app < seed.sql` |
| `tee` | Write to a file and stdout | `command \| tee output.log` |
| `xargs` | Build arguments from stdin | `find . -name '*.py' \| xargs wc -l` |
| `/dev/null` | Discard output | `command > /dev/null 2>&1` |

Pipelines fail in subtle ways. `set -o pipefail` makes the pipeline return the first failing command’s status, not just the last command’s status. That is why `set -euo pipefail` is the default for serious scripts.

### D.7 Package management

Ubuntu uses `apt` and `dpkg`. Install system tools with `apt`; install Python packages with `uv` or a virtual environment, never with `sudo pip`.

RUN IN: WSL2 Ubuntu (Bash)

```bash
sudo apt update
sudo apt install -y ripgrep jq
apt list --installed | grep ripgrep
dpkg -l | grep jq
```

- `apt update` refreshes package indexes; it does not upgrade installed packages.
- `apt upgrade` upgrades packages; review the list before confirming on a server.
- Prefer official repositories and pinned versions in production.
- Do not run `sudo pip install`; it can overwrite system Python packages. Use `uv` in the project.

### D.8 Line endings and cross-boundary permissions

Windows uses CRLF (`\r\n`); Linux uses LF (`\n`). A Bash script with CRLF fails with `/bin/bash^M: bad interpreter`.

- Check a file with `file script.sh` or `sed -n '1p' script.sh | od -c`.
- Convert with `sed -i 's/\r$//' script.sh` or change the editor status bar from CRLF to LF.
- Commit a `.gitattributes` file so Git normalizes endings:

```gitattributes
* text=auto eol=lf
*.sh text eol=lf
*.ps1 text eol=crlf
```

Permissions across boundaries are also different:

- Files under `/mnt/c` are governed by Windows ACLs; Linux `chmod` may appear to succeed but have limited effect.
- Docker bind mounts preserve host UID/GID. A container running as a non-root user may be unable to write files created by your WSL user, or may create root-owned files on the host.
- Fix ownership deliberately (`sudo chown -R "$USER":"$USER" .`) or use named volumes for database data.
- Never “fix” permission errors with `chmod 777`; it grants write access to every user.
- Mount configuration read-only where possible (`:ro`) and keep secrets out of bind-mounted directories.

### Production & Security

- **Production**: Use `set -euo pipefail` in every script. Validate inputs. Never `eval` untrusted data.
- **Production**: Commit `.gitattributes`, use LF for shell scripts, and test scripts in the same shell they will run in CI.
- **Security**: Scripts that handle secrets should read from environment variables or secret managers, not hardcode values.
- **Security**: Do not run `sudo pip`; isolate Python dependencies with `uv` or a virtual environment. Treat Docker bind-mount ownership as a security boundary.

### Checkpoint D

- [ ] You created `psql-manager.sh` with `set -euo pipefail`.
- [ ] You can run it with `./psql-manager.sh` from WSL2.
- [ ] You created `run-psql.ps1` and ran it from PowerShell.
- [ ] You can explain what `set -euo pipefail` does.
- [ ] You can export an environment variable and explain how `PATH` resolves commands.
- [ ] You can redirect stdout and stderr, and explain why `2>&1` works.
- [ ] You can prevent CRLF failures with `.gitattributes`.

## Production considerations (Part D)

- Keep scripts in version control, start them with `set -euo pipefail`, and run `shellcheck` in CI.
- Make scripts idempotent: safe to re-run after a partial failure.
- Send diagnostics to `stderr`, keep machine-readable output on `stdout`, and log enough context to reproduce a failure.

## Security notes (Part D)

- Quote every variable expansion unless word splitting is intended.
- Avoid `eval`, and validate or allowlist any input that reaches a command.
- Do not put secrets in command-line arguments or debug output; use environment variables or a secret store, and set a restrictive `umask`.

### Active recall — Part D

Answer with the book closed.

**Basic (5)**
1. What does `#!/usr/bin/env bash` do?
2. What does `set -euo pipefail` do?
3. What does `${VAR:-default}` mean?
4. How do you make a script executable?
5. How do you run a WSL script from PowerShell?

**Conceptual (5)**
6. Why use `#!/usr/bin/env bash` instead of `#!/bin/bash`?
7. What does `pipefail` catch that `set -e` misses?
8. What is the difference between `$*`, `$@`, and `"$@"`?
9. Why quote variables in Bash?
10. How does `wsl -d Ubuntu --cd ~` work?

**Coding (3)**
11. Write a script that takes a database name as `$1` and connects to it.
12. Write a script that checks if Docker is running and starts it if not.
13. Write a one-liner to find all `.sh` files in `~/projects` and make them executable.

**Real-world scenario (2)**
14. A script works in WSL but fails in GitHub Actions. Common causes?
15. You need to pass a password to a script securely. How?

**Explain it to a child (1)**
16. How would you explain a Bash script to a 10-year-old?

---

## Part E — Common Errors and Fixes

| Error | Cause | Fix |
|---|---|---|
| `wsl: command not found` | WSL not installed or PATH issue | Install WSL2; restart terminal |
| `Permission denied` on `./script.sh` | Not executable | `chmod +x script.sh` |
| `ssh: Permission denied (publickey)` | Wrong key, agent not running, key not on GitHub | Check `ssh-add -l`; verify GitHub key |
| `psql: connection refused` | Wrong host/port, Docker not running | Check `docker compose ps`; use `localhost:5433` from host |
| `bash: script.sh: /bin/bash^M: bad interpreter` | Windows line endings (CRLF) | `sed -i 's/\r$//' script.sh` or configure Git `core.autocrlf=input` |
| `No such file or directory` for `~/projects` | Directory doesn't exist | `mkdir -p ~/projects` |
| `ssh-agent: command not found` | OpenSSH not installed | `sudo apt update && sudo apt install openssh-client` |

## Production considerations (Part E)

- Capture the full error, command, and exit code in logs so the fix is reproducible; "it broke" is not a diagnosis.
- Automate the common fixes with linting, CI, and pre-commit hooks instead of relying on memory.
- Keep a short runbook of environment-specific errors (Docker not running, wrong port, CRLF) so on-call does not rediscover them.

## Security notes (Part E)

- Error messages shown to users must not leak filesystem paths, SQL, secrets, or stack traces.
- Sanitize logs; redact tokens, passwords, and connection strings before they reach a log aggregator.
- If an error exposed a private key or secret, rotate it immediately rather than only fixing the symptom.

---

## Practice

Do the exercises before opening the solutions. Each exercise includes a time-box and a hint ladder — attempt the problem for the stated time before opening any hint.

### Exercise 1 — WSL2 setup verification (time-box: 5 minutes)

Verify your WSL2 installation is healthy and Ubuntu is version 2.

<details>
<summary>Hint 1 — direction</summary>
Use `wsl -l -v` to list distributions and their versions.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Run `wsl -l -v` in PowerShell. Look for Ubuntu with VERSION 2. If it says 1, run `wsl --set-version Ubuntu 2`.
</details>

<details>
<summary>Full solution</summary>

RUN IN: PowerShell

```powershell
wsl -l -v
# Expected output:
#   NAME      STATE    VERSION
# * Ubuntu    Running  2
```

If VERSION is 1: `wsl --set-version Ubuntu 2` (takes a minute).
**Common wrong turns:** Running in CMD instead of PowerShell (works but output format differs); forgetting to restart after `wsl --install`.
</details>

### Exercise 2 — Filesystem navigation (time-box: 5 minutes)

Create a project directory in the Linux filesystem, navigate to it, and create a file.

<details>
<summary>Hint 1 — direction</summary>
Use `mkdir -p`, `cd`, and `touch`. Stay in `~`, not `/mnt/c`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`mkdir -p ~/projects/backend-journey && cd ~/projects/backend-journey && touch README.md`
</details>

<details>
<summary>Full solution</summary>

RUN IN: WSL2 Ubuntu (Bash)

```bash
mkdir -p ~/projects/backend-journey
cd ~/projects/backend-journey
touch README.md
ls -la
```

**Expected:** `README.md` listed with `-rw-r--r--` permissions.
**Common wrong turns:** Creating under `/mnt/c/Users/...` (slow I/O); using Windows paths with backslashes.
</details>

### Exercise 3 — Permission practice (time-box: 5 minutes)

Create a script, make it executable, and run it.

<details>
<summary>Hint 1 — direction</summary>
Create a file with a shebang and `echo`, then `chmod +x`, then run with `./`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
RUN IN: WSL2 Ubuntu (Bash)

```bash
cat > hello.sh << 'EOF'
#!/usr/bin/env bash
echo "Hello from WSL2!"
EOF
chmod +x hello.sh
./hello.sh
```
</details>

<details>
<summary>Full solution</summary>

RUN IN: WSL2 Ubuntu (Bash)

```bash
cat > hello.sh << 'EOF'
#!/usr/bin/env bash
echo "Hello from WSL2!"
EOF
chmod +x hello.sh
./hello.sh
```

**Expected output:** `Hello from WSL2!`
**Common wrong turns:** Forgetting `chmod +x`; running `bash hello.sh` instead of `./hello.sh` (works but misses the point); using `sh` instead of `bash`.
</details>

### Exercise 4 — SSH key generation (time-box: 10 minutes)

Generate an ed25519 SSH key pair and add the public key to GitHub.

<details>
<summary>Hint 1 — direction</summary>
Run `ssh-keygen -t ed25519 -C "your@email.com"`, accept defaults, add passphrase. Copy `.pub` to GitHub.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
RUN IN: WSL2 Ubuntu (Bash)

```bash
ssh-keygen -t ed25519 -C "your@email.com"
# Press Enter for default file, enter passphrase
cat ~/.ssh/id_ed25519.pub
# Copy output to GitHub Settings → SSH and GPG keys → New SSH key
```
</details>

<details>
<summary>Full solution</summary>

RUN IN: WSL2 Ubuntu (Bash)

```bash
ssh-keygen -t ed25519 -C "your@email.com"
# Generating public/private ed25519 key pair.
# Enter file in which to save the key (/home/you/.ssh/id_ed25519): [Enter]
# Enter passphrase: [your passphrase]
# Enter same passphrase again: [your passphrase]

cat ~/.ssh/id_ed25519.pub
# Copy the entire output (ssh-ed25519 AAAA... your@email.com)
```

Then in browser: GitHub → Settings → SSH and GPG keys → New SSH key → Paste → Save.

Verify: `ssh -T git@github.com` → "Hi username! You've successfully authenticated..."
**Common wrong turns:** Using RSA instead of ed25519; copying the private key (id_ed25519) instead of public (id_ed25519.pub); forgetting the passphrase (no passphrase = less secure).
</details>

### Exercise 5 — Cross-shell script trigger (time-box: 10 minutes)

Create a PowerShell script that runs your WSL2 `psql-manager.sh`.

<details>
<summary>Hint 1 — direction</summary>
Create `run-psql.ps1` with `wsl -d Ubuntu --cd ~/projects/backend-journey ./psql-manager.sh`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
RUN IN: PowerShell

```powershell
# run-psql.ps1
wsl -d Ubuntu --cd ~/projects/backend-journey ./psql-manager.sh
```
Run from PowerShell: `.\run-psql.ps1`
</details>

<details>
<summary>Full solution</summary>

RUN IN: PowerShell

```powershell
# run-psql.ps1
wsl -d Ubuntu --cd ~/projects/backend-journey ./psql-manager.sh
```

Run in PowerShell:
RUN IN: PowerShell

```powershell
.\run-psql.ps1
```

**Expected:** Opens a `psql` prompt connected to `app` (if Docker is running and the database exists).
**Common wrong turns:** Wrong path in `--cd` (use Linux path `~/projects/...` not Windows); `psql-manager.sh` not executable; Docker not running.
</details>

### Exercise 6 — Debug a permission error (time-box: 5 minutes)

A script fails with `Permission denied`. Fix it.

<details>
<summary>Hint 1 — direction</summary>
Check permissions with `ls -l`. Add execute bit with `chmod +x`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
RUN IN: WSL2 Ubuntu (Bash)

```bash
ls -l broken.sh
# -rw-r--r-- 1 you you 50 Nov 24 10:00 broken.sh
chmod +x broken.sh
./broken.sh
```
</details>

<details>
<summary>Full solution</summary>

RUN IN: WSL2 Ubuntu (Bash)

```bash
ls -l broken.sh
# Shows no 'x' bits
chmod +x broken.sh
./broken.sh
```

**Expected:** Script runs.
**Common wrong turns:** Running `chmod 777` (security risk); using `sudo` unnecessarily; editing the file in Windows (adds CRLF line endings).
</details>

### Exercise 7 — Fix CRLF line endings (time-box: 5 minutes)

A script edited in VS Code on Windows fails with `/bin/bash^M: bad interpreter`.

<details>
<summary>Hint 1 — direction</summary>
Convert line endings with `sed` or configure Git to use LF.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
RUN IN: WSL2 Ubuntu (Bash)

```bash
sed -i 's/\r$//' script.sh
# Or in VS Code: bottom right CRLF → LF, then save
```
</details>

<details>
<summary>Full solution</summary>

RUN IN: WSL2 Ubuntu (Bash)

```bash
sed -i 's/\r$//' script.sh
./script.sh
```

**Expected:** Script runs without the `^M` error.
**Common wrong turns:** Running `sed` without `-i` (outputs to stdout, doesn't fix file); not configuring Git `core.autocrlf=input` to prevent recurrence.
</details>

### Exercise 8 — Process and port triage (time-box: 10 minutes)

Start a temporary web server, find the process that owns port `8000`, and stop it gracefully.

<details>
<summary>Hint 1 — direction</summary>
Start `python3 -m http.server 8000` in the background, inspect with `ss` and `pgrep`, then send `SIGTERM`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
RUN IN: WSL2 Ubuntu (Bash)

```bash
python3 -m http.server 8000 &
ss -tulpn | grep 8000
pgrep -af "http.server"
kill -TERM <pid>
```
</details>

<details>
<summary>Full solution</summary>

RUN IN: WSL2 Ubuntu (Bash)

```bash
python3 -m http.server 8000 &
# [1] 4242
ss -tulpn | grep 8000
# tcp LISTEN 0 5 0.0.0.0:8000 0.0.0.0:* users:(("python3",pid=4242,fd=3))
pgrep -af "http.server"
# 4242 python3 -m http.server 8000
kill -TERM 4242
# The server exits cleanly.
```

**Expected:** The port is free after `SIGTERM`; `ss -tulpn | grep 8000` returns nothing.
**Common wrong turns:** Using `kill -9` first (skips cleanup); killing the wrong PID; leaving the job running in the background.
</details>

---

## When to use / when not to

| Decision | Use it when | Avoid it when |
|---|---|---|
| **WSL2** | Daily backend development on Windows | You only need lightweight CLI tools |
| **Linux filesystem (`~/`)** | All project code, databases, builds | Accessing Windows-only files |
| **`/mnt/c`** | Reading Windows downloads, config | Writing project files (substantially slower) |
| **Bash scripts** | Automation, CI/CD, DevOps tasks | Complex logic better suited to Python |
| **ed25519 SSH keys** | All new keys (GitHub, servers, CI) | Legacy systems requiring RSA |
| **ssh-agent** | Interactive development sessions | Non-interactive CI (use deployed keys) |
| **`chmod 600` for SSH** | Private keys, secrets | Public files, scripts |
| **`set -euo pipefail`** | Every Bash script | One-liners, throwaway commands |
| **`SIGTERM`** | Normal process shutdown | A process ignores it after a reasonable timeout |
| **`SIGKILL`** | Last-resort termination | Normal shutdown, cleanup, or database writes |
| **Environment variables** | Configuration and feature flags | Secrets in shell history or committed files |
| **`.gitattributes` with LF** | Shell scripts and cross-platform repos | Binary files that must keep exact bytes |
| **Docker bind mounts** | Live code during development | Database data or secrets in production |

---

## Active recall — Chapter 02a

Answer with the book closed.

**Basic (10)**
1. What command shows WSL distributions and versions?
2. What is the Linux home directory path in WSL2?
3. What does `chmod +x` do?
4. What does `ssh-keygen -t ed25519` generate?
5. Where does the SSH public key go?
6. What does `ssh-agent` do?
7. What is the shebang line?
8. What does `set -euo pipefail` do?
9. How do you run a WSL command from PowerShell?
10. What causes `/bin/bash^M: bad interpreter`?

**Conceptual (10)**
11. Why is `~/projects` faster than `/mnt/c/projects`?
12. Why use ed25519 over RSA?
13. Why must private keys be `chmod 600`?
14. What does `pipefail` catch?
15. Why quote variables in Bash?
16. What is the difference between a login shell and interactive shell?
17. How does `wsl --cd` work?
18. Why use `${VAR:-default}` in scripts?
19. What is the SSH handshake?
20. When would you use a Bash script vs Python?

**Coding (5)**
21. Write a script that creates a dated backup of a file.
22. Write the `~/.ssh/config` to use a specific key for `github.com`.
23. Write a one-liner to make all `.sh` files in `~/scripts` executable.
24. Write the PowerShell command to run `ls -la` in WSL2 Ubuntu.
25. Write a script that checks if a command exists and installs it if not.

**Real-world scenario (3)**
26. Your CI pipeline fails with "Permission denied (publickey)". Debug steps?
27. A new team member needs WSL2 set up. What's your checklist?
28. You're deploying to a server via SSH from GitHub Actions. How do you handle the private key?

**Explain it to a child (1)**
29. How would you explain the difference between Windows and Linux filesystems to a 10-year-old?

**Module 2 breadth (8)**
30. What is the difference between a user, a group, and `sudo`?
31. What does `id` show, and why does it matter for file access?
32. Why prefer `SIGTERM` over `SIGKILL`?
33. What does `set -o pipefail` change about a pipeline?
34. What is the difference between `export VAR=value` and `VAR=value`?
35. How does the shell use `PATH` to find a command?
36. Why does a Docker bind mount sometimes create root-owned files?
37. What goes in `.gitattributes` to keep shell scripts LF-only?

---

## Spaced repetition

| Interval | Activity |
|---|---|
| Day 1 | Re-run Exercises 1–7 without hints. |
| Day 3 | Generate a new SSH key; add to a test GitHub repo. |
| Day 7 | Write a Bash script that automates your `docker compose up` + `psql` workflow. |
| Day 14 | Explain WSL2 architecture to a colleague from memory. |
| Day 30 | Review when you use Bash in Part 5 (SQLAlchemy/Alembic migrations). |
| Day 60 | From a fresh WSL2 shell, set up a project, fix a CRLF script, add a `.gitattributes`, and explain process and permission boundaries without notes. |

---

## Flashcards

Deck export: [`book/revision/02a-linux-wsl2-and-shells.tsv`](revision/02a-linux-wsl2-and-shells.tsv), cards `02a-001` to `02a-016`.

| # | Front | Back |
|---|---|---|
| 1 | What is WSL2? | A real Linux kernel in a lightweight Hyper-V VM on Windows. |
| 2 | Why develop in `~/` not `/mnt/c`? | Cross-VM file access is substantially slower; the native Linux filesystem is faster. |
| 3 | What does `chmod 755` mean? | Owner: rwx; Group: r-x; Others: r-x. |
| 4 | What does `chmod 600` mean? | Owner: rw-; Group: ---; Others: ---. Required for SSH private keys. |
| 5 | What is ed25519? | Modern elliptic-curve SSH key type; smaller, faster, more secure than RSA. |
| 6 | What does `ssh-agent` do? | Holds decrypted private keys in memory so you don't re-type passphrases. |
| 7 | What is `set -euo pipefail`? | Strict mode: exit on error, unset var, or failed pipe. |
| 8 | What does `${VAR:-default}` do? | Uses `default` if `VAR` is unset or empty. |
| 9 | How do you run a WSL script from PowerShell? | `wsl -d Ubuntu --cd ~/path ./script.sh` |
| 10 | What causes `/bin/bash^M: bad interpreter`? | Windows CRLF line endings; fix with `sed -i 's/\r$//' file`. |
| 11 | What is the Linux filesystem root? | `/` — everything starts here. |
| 12 | What does `wsl -l -v` show? | Installed distributions, state, and WSL version (1 or 2). |
| 13 | What is the difference between a user and a group? | A user is one identity with a UID; a group is a set of users with a shared GID for access. |
| 14 | Why prefer `SIGTERM` over `SIGKILL`? | `SIGTERM` lets the process clean up; `SIGKILL` cannot be caught and may corrupt state. |
| 15 | What does `PATH` do? | It lists directories the shell searches for commands, in order. |
| 16 | How do you keep shell scripts LF-only in Git? | Commit `.gitattributes` with `* text=auto eol=lf` and `*.sh text eol=lf`. |

---

## Quick reference (Bash)

| Task | Command |
|---|---|
| List files | `ls -lah` |
| Change dir | `cd ~` |
| Create file | `touch file.sh` |
| Make executable | `chmod +x file.sh` |
| Print path | `pwd` |
| Show permissions | `ls -l` |
| Change owner | `chown user:group file` |
| Generate SSH key | `ssh-keygen -t ed25519 -C "email"` |
| Start agent + add key | `eval "$(ssh-agent -s)" && ssh-add ~/.ssh/id_ed25519` |
| Test GitHub SSH | `ssh -T git@github.com` |
| Fix CRLF | `sed -i 's/\r$//' file.sh` |
| Run WSL from PowerShell | `wsl -d Ubuntu --cd ~/path ./script.sh` |

---

## What just happened

You set up a production-grade Linux development environment on Windows:

- Installed WSL2 Ubuntu with a real Linux kernel.
- Learned the filesystem hierarchy and why `~/` beats `/mnt/c`.
- Mastered permissions (`chmod`, `chown`) — the first line of security.
- Learned users, groups, processes, signals, and basic network triage.
- Configured environment variables and used pipes, redirection, and `PATH` confidently.
- Generated ed25519 SSH keys and authenticated to GitHub.
- Wrote Bash scripts with `set -euo pipefail` and triggered them cross-shell from PowerShell.
- Fixed CRLF failures and understood permissions across Windows, WSL2, and Docker bind mounts.

The key lesson: **your local environment should mirror production**. WSL2 gives you a real Linux userspace where Python packages, PostgreSQL tools, and Bash automation behave exactly like they do on your servers.

## Next

Next chapter: [03 SQL and Database Design](03-sql-and-database-design/README.md). You will model relational data, design schemas, and query PostgreSQL by hand.

## Resources

| Resource | What it teaches | Difficulty | Tags |
|---|---|---|---|
| [WSL2 Install](https://learn.microsoft.com/en-us/windows/wsl/install) | Official Microsoft installation guide | Beginner | setup, windows |
| [Bash Guide](https://guide.bash.academy/) | Comprehensive Bash tutorial | Intermediate | bash, scripting |
| [SSH Academy](https://ssh.academy/) | SSH keys, agents, config, hardening | Intermediate | ssh, security |
| [Linux Permission Basics](https://linuxjourney.com/lesson/file-permissions) | Interactive permission practice | Beginner | permissions, security |
| [Google Shell Style Guide](https://google.github.io/styleguide/shellguide.html) | Production Bash conventions | Intermediate | style, production |
| [WSL2 Best Practices](https://learn.microsoft.com/en-us/windows/wsl/best-practices) | Performance, filesystem, networking | Intermediate | wsl2, performance |
| [Linux Journey — Processes](https://linuxjourney.com/lesson/processes) | Processes, jobs, and signals | Beginner | processes, linux |
| [Linux Journey — Networking](https://linuxjourney.com/lesson/network) | Linux network basics | Beginner | networking, linux |
| [Git attributes](https://git-scm.com/docs/gitattributes) | Line endings and per-path Git behavior | Intermediate | git, line-endings |
