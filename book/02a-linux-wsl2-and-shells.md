# 02a Linux, WSL2, and Shells

## You are here

You have:

- Installed Python, uv, Git, VS Code, Docker, and PostgreSQL
- Learned the terminal basics
- Deployed a FastAPI app to Render
- Designed and built a database schema

You will:

- Install WSL2 Ubuntu
- Learn Bash, permissions, and SSH
- Understand shell differences
- Write cross-shell scripts

## What you will build

1. A WSL2 Ubuntu environment
2. A Bash script to manage PostgreSQL
3. A cross-shell script to deploy to Render

## Why it matters

- WSL2 lets you run Linux tools on Windows
- Bash is the most common shell in backend development
- Understanding shell differences prevents errors

## New terms

| Term | Definition |
|---|---|
| WSL2 | Windows Subsystem for Linux version 2
| Bash | Bourne Again SHell
| Permissions | Read, write, execute access
| SSH | Secure Shell for remote access

## Before you start

- Windows 10/11 Pro/Enterprise
- At least 2GB disk space
- Virtualization enabled in BIOS

## Part A — Install WSL2 Ubuntu

### A.1 Enable WSL

```powershell
wsl --install
```

### A.2 Set WSL2 as default

```powershell
wsl --set-default-version 2
```

### A.3 Install Ubuntu

```powershell
wsl --install -d Ubuntu
```

### A.4 Set up Ubuntu

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y curl git
```

## Part B — Learn Bash

### B.1 Basic commands

```bash
pwd
ls
cd
mkdir
rm
cp
mv
```

### B.2 Permissions

```bash
chmod
chown
ls -l
```

### B.3 SSH

```bash
ssh-keygen
ssh-copy-id
ssh
```

## Part C — Shell Differences

### C.1 PowerShell vs CMD vs Git Bash vs Bash

| Feature | PowerShell | CMD | Git Bash | Bash |
|---|---|---|---|---|
| Path separator | \ | \ | / | / |
| Environment variables | $env:VAR | %VAR% | $VAR | $VAR |
| Piping | | | | |

## Part D — Cross-Shell Scripts

### D.1 Shebang

```bash
#!/bin/bash

# Your script here
```

### D.2 Cross-shell variables

```bash
if [ -z "$1" ]; then
  echo "Usage: $0 <argument>"
  exit 1
fi

# Your script here
```

## What just happened

You installed WSL2 Ubuntu and learned Bash basics.

## Expected output

- WSL2 Ubuntu installed
- Basic Bash commands work
- SSH keys generated

## Checkpoint

Verify WSL2 Ubuntu is running and you can execute Bash commands.

## When to use / when not to

Use WSL2 when:

- You need Linux tools
- You want to run a Linux distribution

Use Bash when:

- You need a powerful shell
- You want to write scripts

## Production considerations

- Use WSL2 for development
- Use Bash for scripting

## Security notes

- Use SSH keys instead of passwords
- Set proper permissions on scripts

## Common errors

- WSL2 not installed
- Bash commands not found
- SSH connection failed

## Practice

### Exercise 1 — Install a package

Problem: Install `tree` package in WSL2 Ubuntu.

<details><summary>Hint 1 — direction</summary>Use `sudo apt` command.</details>
<details><summary>Hint 2 — specific approach</summary>Use `sudo apt install -y tree`.</details>
<details><summary>Full solution</summary>Run `sudo apt update && sudo apt install -y tree` in WSL2 Ubuntu.</details>

### Exercise 2 — Write a script

Problem: Write a Bash script to print "Hello, World!".

<details><summary>Hint 1 — direction</summary>Create a new file with `.sh` extension.</details>
<details><summary>Hint 2 — specific approach</summary>Use `echo` command in the script.</details>
<details><summary>Full solution</summary>Create `hello.sh` file with `echo "Hello, World!"` and run it with `bash hello.sh`.</details>

## Active recall

Answer with the book closed.

1. What is WSL2?
2. What is Bash?
3. How do you set permissions?
4. How do you use SSH?
5. What are shell differences?

## Flashcards

Deck export: [`book/revision/02a-linux-wsl2-and-shells.tsv`](revision/02a-linux-wsl2-and-shells.tsv), cards `02a-001` to `02a-012`.

| # | Front | Back |
|---|---|---|
| 1 | What is WSL2? | Windows Subsystem for Linux version 2
| 2 | What is Bash? | Bourne Again SHell
| 3 | How do you set permissions? | Use `chmod` command
| 4 | How do you use SSH? | Use `ssh` command
| 5 | What are shell differences? | Path separator, environment variables, piping

## Spaced repetition

Day 1 / 3 / 7 / 14 / 30 / 60

## Further resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [Microsoft — WSL2](https://learn.microsoft.com/en-us/windows/wsl/install) | Install and set up WSL2 | Beginner
| [Bash Guide](https://guide.bash.academy/) | Bash commands and scripting | Beginner–Intermediate
| [SSH Guide](https://www.ssh.com/academy/ssh) | SSH basics and advanced usage | Beginner–Advanced
| [Shell Scripting Tutorial](https://www.shellscript.sh/) | Write cross-shell scripts | Intermediate

## Quick reference

### WSL2

```bash
wsl --install
wsl --set-default-version 2
wsl --install -d Ubuntu
```

### Bash

```bash
pwd
ls
cd
mkdir
rm
cp
mv
chmod
chown
ls -l
```

### SSH

```bash
ssh-keygen
ssh-copy-id
ssh
```

## Next

Next chapter: [03 SQL and Database Design](03-sql-and-database-design.md). You will design a schema, write SQL by hand, and connect a real database to the Task API.

If you want the roadmap view, read [Part 1 of the roadmap](../Python-Backend-Engineering-90-Days.md#part-1-web-fundamentals).