<div align="center">

# Claude Code Sound Manager

[中文](README.md)

**A Windows desktop utility that adds event sounds to Claude Code.** Via the hooks mechanism, it plays custom sounds on session start, task completion, input waiting, tool calls and more.

<sub>// One-click install · Per-event toggles · Replaceable sounds · Single-file exe</sub>

<br />

![Python](https://img.shields.io/badge/Python-tkinter-3776ab?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Windows-ClaudeSounds-0078d4?logo=windows&logoColor=white)
![Claude Code](https://img.shields.io/badge/Claude%20Code-hooks-d97757)
![License](https://img.shields.io/badge/License-MIT-green)

</div>

---

## Features

- One-click install/uninstall (writes `~/.claude/settings.json` automatically)
- Independent toggle per event (click to enable/disable)
- Replace sound files, preview playback
- Ships with 6 default sounds (notificationsounds.com, CC-BY)

## Install (end users)

Download `ClaudeSounds.exe` from the release, double-click → "Install" → restart Claude Code.

Requires Git Bash (`bash` on PATH) — usually already present from the Claude Code install.

## Events

| Event | Trigger |
|---|---|
| `session-start` | Session start/resume |
| `stop` | Claude finished a reply (most used) |
| `notification` | Waiting for user input |
| `permission` | Permission confirmation requested |
| `prompt-submit` | User submits a prompt |
| `post-tool-use` | After every tool call (high frequency, disable recommended) |

## Run from source

```bash
uv run python -m claude_sounds
```

## Build the exe

```bash
uv sync --group dev
build.bat
```

Output: `dist\ClaudeSounds.exe`, single file ~10–15MB.

## How it works

1. Copies `play-sound.sh` to `~/.claude/scripts/`
2. Copies default sounds to `~/.claude/sounds/`
3. Registers one `bash ~/.claude/scripts/play-sound.sh <event>` command per event under `hooks` in `~/.claude/settings.json`
4. When Claude Code fires the event, the script plays `~/.claude/sounds/<event>.<ext>` via PowerShell
5. Per-event "disable" = moving the file to `~/.claude/sounds/_disabled/`
6. Global "disable hooks" = removing registrations from `settings.json` (scripts and sounds are kept)

## License

[MIT](./LICENSE)
