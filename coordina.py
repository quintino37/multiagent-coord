#!/usr/bin/env python3
"""Multi-agent SQLite WAL coordination CLI (locks, shared notes, quota tracker, live Markdown board).
Built for running Claude Code, Antigravity, Codex, and local automation agents on the same codebase without conflicts.
"""
import datetime, json, os, re, sqlite3, sys
from pathlib import Path

DB = Path(os.environ.get("COORD_DB", Path(__file__).resolve().parent / "coordina.db"))
BOARD = Path(os.environ.get("COORD_BOARD", Path(__file__).resolve().parent / "BOARD.md"))
LOCK_TTL_HOURS = float(os.environ.get("COORD_TTL_HOURS", "3"))

DEFAULT_AREAS = {
    "web": "Frontend / public web app",
    "backend": "APIs, services, and database",
    "agents": "Autonomous agent workflows",
    "media": "Video / audio / asset pipelines",
    "infra": "Docker, systemd, CI/CD",
}

def con():
    c = sqlite3.connect(DB, timeout=15)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("CREATE TABLE IF NOT EXISTS area (area TEXT PRIMARY KEY, owner TEXT, since TEXT, task TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS note (ts TEXT, author TEXT, text TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS quota (name TEXT PRIMARY KEY, status TEXT, resets TEXT, ts TEXT)")
    for a in DEFAULT_AREAS:
        c.execute("INSERT OR IGNORE INTO area VALUES (?, '', '', '')", (a,))
    return c

def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

def claim(c, area, who, task):
    row = c.execute("SELECT owner, since, task FROM area WHERE area=?", (area,)).fetchone()
    if not row:
        c.execute("INSERT INTO area VALUES (?, '', '', '')", (area,))
        owner, since, cur_task = "", "", ""
    else:
        owner, since, cur_task = row
    if owner and owner != who and since:
        hrs = (datetime.datetime.now() - datetime.datetime.strptime(since, "%Y-%m-%d %H:%M")).total_seconds() / 3600
        if hrs < LOCK_TTL_HOURS:
            print(f"LOCKED: '{area}' is owned by {owner} since {since} ({cur_task}). Leave a note instead.")
            sys.exit(1)
        add_note(c, who, f"auto-reclaimed '{area}' from {owner} (expired after {hrs:.1f}h)")
    c.execute("UPDATE area SET owner=?, since=?, task=? WHERE area=?", (who, now(), task, area))
    c.commit(); write_board(c); print(f"OK: '{area}' claimed by {who}")

def release(c, area, who, summary):
    c.execute("UPDATE area SET owner='', since='', task='' WHERE area=?", (area,))
    add_note(c, who, f"released '{area}': {summary}")
    c.commit(); write_board(c); print(f"OK: '{area}' is now free")

def add_note(c, who, text):
    c.execute("INSERT INTO note VALUES (?,?,?)", (now(), who, text)); c.commit()

def set_quota(c, name, status_txt, resets=""):
    c.execute("INSERT OR REPLACE INTO quota VALUES (?,?,?,?)", (name, status_txt, resets, now()))
    c.commit(); write_board(c); print(f"OK: quota '{name}' updated")

def write_board(c):
    rows = ["| Area | Owner | Since | Task |", "|---|---|---|---|"]
    for a, o, s, t in c.execute("SELECT area, owner, since, task FROM area ORDER BY area"):
        rows.append(f"| `{a}` | {o or 'free'} | {s} | {t} |")
    qrows = ["| Quota | Status | Resets | Updated |", "|---|---|---|---|"]
    for n, st, rs, ts in c.execute("SELECT name, status, resets, ts FROM quota ORDER BY name"):
        qrows.append(f"| `{n}` | {st} | {rs} | {ts} |")
    BOARD.write_text("# Multi-Agent Coordination Board\n\n" + "\n".join(rows) + "\n\n## Quotas\n\n" + "\n".join(qrows) + "\n")

def status(c):
    for a, o, s, t in c.execute("SELECT area, owner, since, task FROM area ORDER BY area"):
        print(f"{a:12} {o or 'free':20} {s:16} {t}")
    print("\nQUOTAS")
    for n, st, rs, ts in c.execute("SELECT name, status, resets, ts FROM quota ORDER BY name"):
        print(f"  {n:16} {st:32} resets {rs or '-':16} ({ts})")
    print("\nRECENT NOTES")
    for ts, who, txt in c.execute("SELECT ts, author, text FROM note ORDER BY ts DESC LIMIT 10"):
        print(f"  {ts} {who}: {txt}")

def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: coordina.py [status | claim AREA WHO TASK | release AREA WHO SUMMARY | note WHO TEXT | quota NAME STATUS [RESETS]]")
    cmd = sys.argv[1]
    c = con()
    if cmd in ("status", "estado"): status(c)
    elif cmd in ("claim", "coger"): claim(c, sys.argv[2], sys.argv[3], " ".join(sys.argv[4:]))
    elif cmd in ("release", "soltar"): release(c, sys.argv[2], sys.argv[3], " ".join(sys.argv[4:]))
    elif cmd in ("note", "nota"): add_note(c, sys.argv[2], " ".join(sys.argv[3:]))
    elif cmd in ("quota", "cuota"): set_quota(c, sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")
    else: sys.exit(f"Unknown command: {cmd}")

if __name__ == "__main__":
    main()
