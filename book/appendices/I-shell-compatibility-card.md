# Appendix I — Shell Compatibility Card

> **You are here:** Reference → [Book index](../README.md) → **Appendix I · Shell Compatibility Card**
>
> **Use for:** translating a command between PowerShell, CMD, Git Bash, and WSL2. Chapters label commands with `# RUN IN:`; this card is the cross-reference.

## 1. Which shell am I in?

| Shell | Typical prompt | Notes |
|---|---|---|
| **PowerShell** | `PS C:\...>` | Windows default; object pipeline; external `.exe` restrictions may apply |
| **CMD** | `C:\...>` | Legacy; `%%` for `%` in batch files |
| **Git Bash** | `user@host MINGW64 ~$` | Bash on Windows; POSIX paths; best for `curl` and scripts |
| **WSL2 Bash** | `user@host:~$` | Real Linux; Docker via WSL2 backend; newline (LF) friendly |

## 2. Environment variables

| Task | PowerShell | CMD | Git Bash / WSL2 |
|---|---|---|---|
| Set (session) | `$env:FOO = "bar"` | `set FOO=bar` | `export FOO=bar` |
| Read | `$env:FOO` | `%FOO%` | `$FOO` |
| Inline for one command | `$env:FOO="bar"; cmd` | `set FOO=bar && cmd` | `FOO=bar cmd` |
| Unset | `Remove-Item Env:FOO` | `set FOO=` | `unset FOO` |

## 3. Line continuation

| Shell | Continuation |
|---|---|
| PowerShell | Backtick `` ` `` at end of line |
| CMD | Caret `^` at end of line |
| Git Bash / WSL2 | Backslash `\` at end of line |

```bash
# Git Bash / WSL2
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Test"}'
```

```powershell
# PowerShell
curl.exe -X POST http://localhost:8000/api/v1/tasks `
  -H "Content-Type: application/json" `
  -d '{"title":"Test"}'
```

## 4. Quoting

| Shell | Single quotes | Double quotes | Escaping |
|---|---|---|---|
| PowerShell | Literal | Expand `$` | Backtick `` ` `` |
| CMD | No special meaning | Literal mostly | `^` and `%%` |
| Git Bash / WSL2 | Literal | Expand `$` | Backslash `\` |

> ⚠️ JSON on Windows is the #1 quoting trap. In PowerShell, prefer `curl.exe` and double quotes, or write the body to a file and use `-d "@body.json"`.

## 5. curl

| Shell | Command |
|---|---|
| Git Bash / WSL2 | `curl ...` |
| PowerShell | `curl.exe ...` (alias `curl` may map to `Invoke-WebRequest`) |
| CMD | `curl.exe ...` |

## 6. Paths

| Concept | PowerShell / CMD | Git Bash / WSL2 |
|---|---|---|
| Separator | `\` | `/` |
| Current dir | `.` | `.` |
| Home | `$HOME` | `~` |
| Drive | `C:\path` | `/c/path` (Git Bash) or `/mnt/c/path` (WSL2) |
| List | `dir` / `Get-ChildItem` | `ls` |

## 7. Virtual environments

| Shell | Activate |
|---|---|
| PowerShell | `.\.venv\Scripts\Activate.ps1` |
| CMD | `.venv\Scripts\activate.bat` |
| Git Bash | `source .venv/Scripts/activate` |
| WSL2 | `source .venv/bin/activate` |

> 💡 With `uv`, prefer `uv run <command>` and skip activation entirely.

## 8. Chaining and operators

| Task | PowerShell | CMD | Bash |
|---|---|---|---|
| Run if first succeeds | `a; if ($?) { b }` | `a && b` | `a && b` |
| Run regardless | `a; b` | `a & b` | `a; b` |
| Pipe | `a \| b` | `a \| b` | `a \| b` |
| Redirect out | `a > out.txt` | `a > out.txt` | `a > out.txt` |
| Redirect err | `a 2> err.txt` | `a 2> err.txt` | `a 2> err.txt` |

## 9. Exit codes

| Shell | Last exit code |
|---|---|
| PowerShell | `$LASTEXITCODE` (external), `$?` (success) |
| CMD | `%ERRORLEVEL%` |
| Bash | `$?` |

## 10. Permissions and line endings

- **CRLF vs LF:** Windows editors may write CRLF; Git Bash and WSL2 expect LF. Add a `.gitattributes` with `* text=auto` and `*.sh text eol=lf`.
- **Executable bit:** WSL2 needs `chmod +x script.sh`; Git Bash ignores it.
- **`chmod`/`chown`:** WSL2 only; they are no-ops or errors in PowerShell/CMD.

## 11. Ports and processes

| Task | PowerShell | CMD | Bash |
|---|---|---|---|
| Listening ports | `Get-NetTCPConnection -State Listen` | `netstat -ano` | `ss -tulpn` |
| Find process on 8000 | `Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess` | `netstat -ano \| findstr :8000` | `lsof -i :8000` |
| Kill by PID | `Stop-Process -Id <pid>` | `taskkill /PID <pid> /F` | `kill <pid>` |

## 12. The top ten gotchas

1. `curl` in PowerShell is an alias — use `curl.exe`.
2. JSON quoting breaks first; write the body to a file when in doubt.
3. `%` in CMD batch files must be `%%`.
4. Backtick is PowerShell's continuation, not backslash.
5. `.env` loading differs; use `pydantic-settings` and an explicit loader.
6. Git Bash paths (`/c/...`) differ from WSL2 (`/mnt/c/...`).
7. Activation scripts differ by shell; `uv run` avoids the problem.
8. CRLF breaks shell scripts under WSL2; set `.gitattributes`.
9. `chmod`/`chown` do nothing outside WSL2.
10. Exit codes live in different variables per shell.

## See also

- [00 — Setup](../00-setup.md) for install and verification.
- [02a — Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) for the deep dive.
- [Appendix A — Command Cheat Sheet](A-command-cheat-sheet.md) for the commands themselves.
