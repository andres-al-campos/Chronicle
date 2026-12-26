"""What you did in Claude Code during a period, read from its session files.

claude.ai exports don't hold it, so without this an entry says "nothing built"
about a fortnight spent building. No model is called here: counts are exact,
and the excerpts go into the synthesis call so it can write the notes."""

from __future__ import annotations

import functools
import html
import json
import os
import re
from datetime import datetime
from pathlib import Path

# What a period sends to the synthesis call, at most.
EXCERPT_WORDS = 15_000

_INJECTED = re.compile(
    r"<(system-reminder|command-[\w-]+|local-command-[\w-]+|task-notification|side-sessions-event|"
    r"ci-monitor-event|agent-message|bash-\w+|pasted_content)\b[^>]*>.*?</\1\b[^>]*>",
    re.S,
)
_NOT_TYPED = ("[Request interrupted", "Caveat:", "This session is being continued", "Base directory")


def _claude_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def _app_sessions_dir() -> Path:
    default = Path.home() / "Library/Application Support/Claude/claude-code-sessions"
    return Path(os.environ.get("CHRONICLE_APP_SESSIONS") or default)


def _opened_in_app() -> dict[str, dict]:
    """Sessions you opened in the desktop app. Scripts that call Claude aren't
    listed, and their prompts otherwise look typed."""
    found = {}
    for path in _app_sessions_dir().rglob("*.json"):
        try:
            meta = json.loads(path.read_text("utf-8"))
            found[meta.get("cliSessionId")] = meta
        except (ValueError, AttributeError, OSError):
            continue
    return found


@functools.lru_cache(maxsize=None)
def _project(cwd: str) -> str:
    path = Path(cwd.split("/.claude/worktrees/")[0])
    # Home, a scratch folder, or a folder that only holds projects.
    holds_projects = path.is_dir() and not (path / ".git").exists() and any(path.glob("*/.git"))
    if path == Path.home() or "scratch-workspaces" in cwd or holds_projects:
        return "(no project)"
    return path.name


def _day(timestamp: str) -> str:
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d")


def _text(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict))


def _typed(record: dict, spawn_brief: bool) -> list[tuple[str, str, str]]:
    """(id, timestamp, words) for what you wrote in one transcript record."""
    if record.get("isSidechain") or record.get("isCompactSummary"):
        return []
    if record.get("type") == "attachment":  # sent while Claude was working
        a = record.get("attachment", {})
        if a.get("type") != "queued_command" or a.get("commandMode") != "prompt":
            return []
        content, origin = a.get("prompt"), a.get("origin")
    elif record.get("type") == "user":
        answers = (record.get("toolUseResult") or {})
        answers = answers.get("answers") if isinstance(answers, dict) else None
        if answers:  # a question card, picked or typed
            said = "; ".join(
                ", ".join(v) if isinstance(v, list) else str(v)
                for v in answers.values()
                if not str(v).startswith("[User did not answer")
            )
            return [(record.get("uuid"), record.get("timestamp"), said)] if said else []
        if record.get("toolUseResult"):
            return []
        content, origin = record["message"].get("content"), record.get("origin")
    else:
        return []
    text = _text(content)
    if "<wake" in text:  # a project thread: each message is tagged with its author
        out = []
        for attrs, body in re.findall(r"<message\b([^>]*)>(.*?)</message>", text, re.S):
            mid, sent = re.search(r'\sid="([^"]+)"', attrs), re.search(r'sent-at="([^"]+)"', attrs)
            if 'from="human"' in attrs and mid and sent:
                out.append((mid[1], sent[1], html.unescape(body).strip()))
        return out
    if record.get("isMeta") or record.get("promptSource") == "system":
        return []
    if (origin or {}).get("kind", "human") != "human":
        return []
    text = _INJECTED.sub("", text).strip()
    if not text or text.startswith(_NOT_TYPED) or spawn_brief:
        return []
    return [(record.get("uuid"), record.get("timestamp"), text)]


def _reply(record: dict) -> str:
    """The words Claude showed you in one record, if any."""
    content = record.get("message", {}).get("content")
    if not isinstance(content, list):
        return ""
    for block in content:
        if block.get("name") == "mcp__hearthbot__post_message":
            return max((v for v in block.get("input", {}).values() if isinstance(v, str)), key=len, default="")
    return _text(content).strip()


def collect(start: str, end: str) -> dict[str, dict]:
    """Project name → sessions worked on between two local dates (inclusive)."""
    listed = _opened_in_app()
    projects: dict[str, dict] = {}
    seen: set[str] = set()
    since = datetime.fromisoformat(start).astimezone().timestamp()
    for path in sorted((_claude_dir() / "projects").glob("*/*.jsonl")):
        if path.stat().st_mtime < since:
            continue
        raw = path.read_text("utf-8", errors="replace")
        meta = listed.get(path.stem)
        if not meta and '"entrypoint":"cli"' not in raw and '"projectsSession":true' not in raw:
            continue
        brief_pending = bool(meta and meta.get("spawnSeed"))  # Claude wrote its first message
        session, name, in_range = None, None, False
        for line in raw.splitlines():
            try:
                record = json.loads(line)
            except ValueError:  # a line still being written
                continue
            if record.get("type") == "assistant":
                reply = _reply(record)
                if reply and in_range and session and not record.get("isSidechain"):
                    session["closing"] = reply
                continue
            typed = _typed(record, brief_pending)
            if record.get("type") == "user" and not record.get("isMeta") and not record.get("toolUseResult"):
                brief_pending = False
            for key, stamp, text in typed:
                in_range = bool(stamp) and start <= _day(stamp) <= end
                if not in_range or key in seen or not record.get("cwd"):
                    continue
                seen.add(key)
                if session is None:
                    name = _project(record["cwd"])
                    session = {"title": (meta or {}).get("title") or "untitled",
                               "messages": [], "closing": "", "days": set(), "words": 0}
                    projects.setdefault(name, {"sessions": []})["sessions"].append(session)
                session["messages"].append(text)
                session["words"] += len(text.split())
                session["days"].add(_day(stamp))
    _add_history(projects, start, end)
    return projects


def _add_history(projects: dict, start: str, end: str) -> None:
    """Claude Code deletes old transcripts but keeps what you typed in the
    terminal, so periods before the transcripts still count."""
    path = _claude_dir() / "history.jsonl"
    if not path.exists():
        return
    found: dict[str, dict] = {}
    for line in path.read_text("utf-8", errors="replace").splitlines():
        try:
            record = json.loads(line)
            day = datetime.fromtimestamp(record["timestamp"] / 1000).strftime("%Y-%m-%d")
            text, cwd = record["display"].strip(), record["project"]
        except (ValueError, KeyError, TypeError):
            continue
        session_id = record.get("sessionId") or f"{cwd}:{day}"
        if not (start <= day <= end) or not text or text.startswith("/"):
            continue
        if any((_claude_dir() / "projects").glob(f"*/{session_id}.jsonl")):
            continue  # already read in full
        if session_id not in found:
            found[session_id] = {"title": "untitled", "messages": [], "closing": "", "days": set(), "words": 0}
            projects.setdefault(_project(cwd), {"sessions": []})["sessions"].append(found[session_id])
        session = found[session_id]
        session["messages"].append(text)
        session["words"] += len(text.split())
        session["days"].add(day)


def _clip(text: str, words: int) -> str:
    parts = text.split()
    return " ".join(parts[:words]) + (" …" if len(parts) > words else "")


def brief(projects: dict[str, dict]) -> str:
    """The block a synthesis call receives. Empty when there was no work."""
    if not projects:
        return ""
    total = sum(s["words"] for p in projects.values() for s in p["sessions"]) or 1
    ranked = sorted(projects.items(), key=lambda kv: -sum(s["words"] for s in kv[1]["sessions"]))
    lines = ["# Claude Code work in this period", "", "| Project | Sessions | Days | Share of words typed |", "|---|---|---|---|"]
    for name, p in ranked:
        words = sum(s["words"] for s in p["sessions"])
        days = set().union(*(s["days"] for s in p["sessions"]))
        lines.append(f"| {name} | {len(p['sessions'])} | {len(days)} | {words / total:.0%} |")
    count = sum(len(p["sessions"]) for p in projects.values())
    # Share the excerpt budget between sessions: what was asked, and where it ended.
    each = max(EXCERPT_WORDS // count, 40)
    used = 0
    for name, p in ranked:
        lines += ["", f"## {name}"]
        for s in sorted(p["sessions"], key=lambda s: -s["words"]):
            if used >= EXCERPT_WORDS:
                lines.append(f"- {s['title']}")
                continue
            asked = _clip(" / ".join(s["messages"]), each * 2 // 3)
            ended = _clip(s["closing"], each // 3)
            used += len(asked.split()) + len(ended.split())
            lines += [f"- **{s['title']}**", f"  You: {asked}"] + ([f"  Ended: {ended}"] if ended else [])
    return "\n".join(lines) + "\n\n---\n\n"
