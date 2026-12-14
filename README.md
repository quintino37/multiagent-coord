# 🤝 multiagent-coord

**Zero-dependency SQLite WAL coordinator so multiple AI coding agents (Claude Code, Antigravity, Codex, Cursor, local scripts) can work on the same codebase without stepping on each other.**

> *Built in production at [MyBestia](https://mybestia.com) — [YouTube @fjqg](https://youtube.com/@fjqg) · [Ko-fi](https://ko-fi.com/mybestia)*

## Why? / ¿Por qué?
When running 2+ autonomous coding agents on the same repository, they inevitably overwrite each other's files, duplicate work, or burn weekly token quotas. `multiagent-coord` solves this with **one single Python file + SQLite WAL**:

- **Area locks with auto-TTL** (`claim` / `release`): if Agent A owns `web`, Agent B gets exit code `1` (`LOCKED`) and works on another area.
- **Shared inbox / handoff notes** (`note`): agents pass instructions, URLs, and decisions without human copy-paste.
- **Quota tracking** (`quota`): track weekly/monthly API usage across providers in one place.
- **Auto-generated Markdown dashboard** (`BOARD.md`).

## Quick Start

```bash
python3 coordina.py status
python3 coordina.py claim web ClaudeCode "Deploying PWA manifest"
python3 coordina.py note Antigravity "Phase 1 Godot 4.8 done at 60 FPS"
python3 coordina.py release web ClaudeCode "PWA live on production"
```

Drop this single rule into your `CLAUDE.md` / agent global rules:
> *Before editing any area, run `coordina.py claim AREA AGENT "task"`. If LOCKED, do not touch it. When done, run `coordina.py release AREA AGENT "summary"`.*

## License
MIT © [MyBestia](https://mybestia.com)
