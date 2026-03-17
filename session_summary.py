"""
claude-session-memory — Automatic session summaries for Claude Code.

Reads Claude Code's history.jsonl, groups messages by session,
and generates structured markdown summaries for memory continuity.

Usage:
    python session_summary.py                    # Summary of latest session
    python session_summary.py --all              # All sessions
    python session_summary.py --last 3           # Last 3 sessions
    python session_summary.py --project "path"   # Filter by project path
    python session_summary.py --tz -4            # Set timezone offset (default: UTC)
"""

__version__ = "1.0.0"

import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from collections import defaultdict
from typing import Optional


# === Paths ===
CLAUDE_DIR = Path.home() / ".claude"
HISTORY_FILE = CLAUDE_DIR / "history.jsonl"


def get_memory_dir(project_slug: Optional[str] = None) -> Path:
    """Get the memory directory for the current or specified project."""
    if project_slug:
        return CLAUDE_DIR / "projects" / project_slug / "memory"
    # Default: use current working directory slug
    cwd = os.getcwd()
    slug = cwd.replace("/", "-").replace("\\", "-").replace(":", "-").lstrip("-")
    return CLAUDE_DIR / "projects" / slug / "memory"


def detect_project_slug() -> Optional[str]:
    """Try to detect the project slug from the .claude/projects directory."""
    projects_dir = CLAUDE_DIR / "projects"
    if not projects_dir.exists():
        return None

    # List all project directories that have a memory folder
    candidates = []
    for d in projects_dir.iterdir():
        if d.is_dir() and (d / "memory").exists():
            candidates.append(d.name)

    if len(candidates) == 1:
        return candidates[0]
    elif len(candidates) > 1:
        print("[INFO] Multiple projects found:")
        for i, c in enumerate(candidates):
            print(f"  {i + 1}. {c}")
        print("[INFO] Use --slug to specify which one, or --output for a custom directory.")
        return None
    return None


def load_history() -> list[dict]:
    """Load the complete Claude Code history."""
    if not HISTORY_FILE.exists():
        print(f"[ERROR] history.jsonl not found at {HISTORY_FILE}")
        print("[INFO]  Make sure Claude Code has been used at least once.")
        sys.exit(1)

    entries = []
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return entries


def group_by_session(entries: list[dict]) -> dict[str, list[dict]]:
    """Group entries by sessionId, sorted by timestamp."""
    sessions = defaultdict(list)
    for entry in entries:
        sid = entry.get("sessionId", "unknown")
        sessions[sid].append(entry)

    # Sort messages within each session by timestamp
    for sid in sessions:
        sessions[sid].sort(key=lambda x: x.get("timestamp", 0))

    return dict(sessions)


def make_tz(tz_offset: float) -> timezone:
    """Create a timezone from an offset in hours (supports half-hours like 5.5)."""
    return timezone(timedelta(hours=tz_offset))


def format_timestamp(ts_ms: int, tz_offset: float = 0) -> str:
    """Convert timestamp in milliseconds to readable date."""
    dt = datetime.fromtimestamp(ts_ms / 1000, tz=make_tz(tz_offset))
    return dt.strftime("%Y-%m-%d %H:%M")


def format_date_short(ts_ms: int, tz_offset: float = 0) -> str:
    """Return just the date YYYY-MM-DD."""
    dt = datetime.fromtimestamp(ts_ms / 1000, tz=make_tz(tz_offset))
    return dt.strftime("%Y-%m-%d")


def extract_topics(messages: list[dict], custom_keywords: Optional[dict] = None) -> list[str]:
    """Extract main topics from user messages using keyword matching.

    Uses word-boundary regex for short keywords to avoid false positives
    (e.g., "ui" matching "build", "git" matching "digital").
    """
    topics = []

    # Default keywords — extend with custom_keywords if provided
    # Short keywords (<=4 chars) use word-boundary regex to avoid false positives
    keywords = {
        r"\bapi\b": "API/Config",
        r"\bauth\b": "Authentication",
        "backend": "Backend",
        r"\bbug\b": "Bug fix",
        "build": "Build/CI",
        "cache": "Caching",
        "claude": "Claude AI",
        "config": "Configuration",
        "database": "Database",
        "deploy": "Deployment",
        "docker": "Docker",
        r"\berror": "Error handling",
        "frontend": "Frontend",
        r"\bgit\b": "Git",
        r"\bhook": "Hooks",
        "install": "Installation",
        r"\blint": "Linting",
        r"\bloop\b": "Loop/Automation",
        "memory": "Memory system",
        "migrat": "Migration",
        "obsidian": "Obsidian",
        "optimiz": "Optimization",
        "performance": "Performance",
        "plugin": "Plugin",
        "refactor": "Refactoring",
        "security": "Security",
        "setup": "Setup",
        "supabase": "Supabase",
        "telegram": "Telegram",
        r"\btest": "Testing",
        "typescript": "TypeScript",
        r"\bui\b": "UI/UX",
        r"\bvps\b": "VPS/Server",
    }

    if custom_keywords:
        keywords.update(custom_keywords)

    all_text = " ".join(
        msg.get("display", "").lower() for msg in messages
    )

    for pattern, label in keywords.items():
        if label not in topics and re.search(pattern, all_text):
            topics.append(label)

    return topics


def extract_decisions(messages: list[dict]) -> list[str]:
    """Extract important decisions using simple heuristics.

    Looks for short affirmative/negative responses that follow a longer message,
    suggesting the user made a decision about a proposal.
    """
    decisions = []
    decision_markers = [
        "yes", "no", "agreed", "let's do", "sounds good", "perfect",
        "let's not", "skip", "later", "approved", "go ahead",
        "makes sense", "do it", "ok", "sure", "nah",
    ]

    for i, msg in enumerate(messages):
        text = msg.get("display", "").lower().strip()
        if any(marker in text for marker in decision_markers) and len(text) < 100:
            if i > 0:
                context = messages[i - 1].get("display", "")[:120]
                if context and len(context) > 10:
                    decisions.append(f"'{text}' -> re: {context}")

    return decisions[-10:]


def get_user_messages(messages: list[dict]) -> list[str]:
    """Filter to only user messages, excluding slash commands and very short ones."""
    return [
        msg.get("display", "")
        for msg in messages
        if not msg.get("display", "").startswith("/")
        and len(msg.get("display", "")) > 5
    ]


def generate_summary(session_id: str, messages: list[dict], tz_offset: float = 0) -> str:
    """Generate a markdown summary for a session."""
    if not messages:
        return ""

    first_ts = messages[0].get("timestamp", 0)
    last_ts = messages[-1].get("timestamp", 0)
    start = format_timestamp(first_ts, tz_offset)
    end = format_timestamp(last_ts, tz_offset)
    date = format_date_short(first_ts, tz_offset)
    duration_min = (last_ts - first_ts) / 1000 / 60
    num_msgs = len(messages)
    topics = extract_topics(messages)
    user_msgs = get_user_messages(messages)
    decisions = extract_decisions(messages)

    first_msgs = user_msgs[:3]
    last_msgs = user_msgs[-3:] if len(user_msgs) > 3 else []

    summary = f"""---
session_id: {session_id}
date: {date}
start: {start}
end: {end}
duration_min: {duration_min:.0f}
num_messages: {num_msgs}
type: session
---

# Session {date} ({start} - {end})

**Duration:** {duration_min:.0f} min | **Messages:** {num_msgs}

## Topics
{chr(10).join(f'- {t}' for t in topics) if topics else '- (no topics identified)'}

## Start of conversation
{chr(10).join(f'> {m[:150]}' for m in first_msgs) if first_msgs else '> (no messages)'}

## End of conversation
{chr(10).join(f'> {m[:150]}' for m in last_msgs) if last_msgs else '> (same as start)'}
"""

    if decisions:
        summary += f"""
## Key decisions
{chr(10).join(f'- {d}' for d in decisions)}
"""

    summary += f"""
## All messages ({num_msgs})
"""

    for msg in messages:
        display = msg.get("display", "").strip()
        if display and not display.startswith("/"):
            ts = format_timestamp(msg.get("timestamp", 0), tz_offset)
            if len(display) > 200:
                display = display[:200] + "..."
            summary += f"- [{ts}] {display}\n"

    return summary


def generate_latest(
    sessions: dict[str, list[dict]],
    max_sessions: int = 3,
    tz_offset: float = 0,
) -> str:
    """Generate latest.md with a summary of the last N sessions."""
    sorted_sessions = sorted(
        sessions.items(),
        key=lambda x: x[1][0].get("timestamp", 0) if x[1] else 0,
        reverse=True,
    )

    latest = """---
name: Recent sessions context
description: Auto-generated summary of recent conversations — read at the start of each session
type: session
auto_generated: true
---

# Recent sessions (auto-generated)

> This file is automatically updated by session_summary.py.
> Read this file at the start of each conversation for context.

"""

    for session_id, messages in sorted_sessions[:max_sessions]:
        if not messages:
            continue

        first_ts = messages[0].get("timestamp", 0)
        last_ts = messages[-1].get("timestamp", 0)
        start = format_timestamp(first_ts, tz_offset)
        end = format_timestamp(last_ts, tz_offset)
        date = format_date_short(first_ts, tz_offset)
        duration_min = (last_ts - first_ts) / 1000 / 60
        num_msgs = len(messages)
        topics = extract_topics(messages)
        user_msgs = get_user_messages(messages)

        latest += f"""***

## {date} ({start} -> {end}) — {duration_min:.0f}min, {num_msgs} msgs

**Topics:** {', '.join(topics) if topics else 'N/A'}

**First messages:**
{chr(10).join(f'> {m[:150]}' for m in user_msgs[:3])}

**Last messages:**
{chr(10).join(f'> {m[:150]}' for m in user_msgs[-3:])}

"""

    return latest


def save_session(session_id: str, summary: str, date: str, sessions_dir: Path) -> Path:
    """Save session summary to file."""
    sessions_dir.mkdir(parents=True, exist_ok=True)
    short_id = session_id[:8]
    filename = f"session_{date}_{short_id}.md"
    filepath = sessions_dir / filename

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(summary)

    return filepath


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Generate session summaries from Claude Code history"
    )
    parser.add_argument("--all", action="store_true", help="Process all sessions")
    parser.add_argument("--last", type=int, default=1, help="Number of recent sessions to process (default: 1)")
    parser.add_argument("--project", type=str, default=None, help="Filter sessions by project path (substring match)")
    parser.add_argument("--slug", type=str, default=None, help="Project slug (directory name in ~/.claude/projects/)")
    parser.add_argument("--tz", type=float, default=0, help="Timezone offset from UTC in hours (e.g., -4, 5.5) (default: 0)")
    parser.add_argument("--output", type=str, default=None, help="Output directory for session files")
    parser.add_argument("--latest-count", type=int, default=3, help="Number of sessions in latest.md (default: 3)")
    parser.add_argument("--version", action="version", version=f"claude-session-memory {__version__}")
    args = parser.parse_args()

    last_n = 999 if args.all else args.last

    # Load and group
    print(f"[INFO] Reading {HISTORY_FILE}...")
    entries = load_history()
    sessions = group_by_session(entries)
    print(f"[INFO] {len(entries)} entries in {len(sessions)} sessions")

    # Filter by project if specified
    if args.project:
        project_sessions = {
            sid: msgs for sid, msgs in sessions.items()
            if any(args.project in msg.get("project", "") for msg in msgs)
        }
        print(f"[INFO] {len(project_sessions)} sessions for project: {args.project}")
    else:
        project_sessions = sessions
        print(f"[INFO] Processing all sessions (use --project to filter)")

    if not project_sessions:
        print("[WARN] No sessions found. Check your --project filter or run Claude Code first.")
        sys.exit(0)

    # Determine output directory
    if args.output:
        sessions_dir = Path(args.output) / "sessions"
    elif args.slug:
        sessions_dir = get_memory_dir(args.slug) / "sessions"
    else:
        slug = detect_project_slug()
        if slug:
            sessions_dir = get_memory_dir(slug) / "sessions"
        else:
            sessions_dir = Path.cwd() / "claude-sessions"
            print(f"[INFO] No project detected. Saving to {sessions_dir}")

    # Sort by timestamp
    sorted_sessions = sorted(
        project_sessions.items(),
        key=lambda x: x[1][0].get("timestamp", 0) if x[1] else 0,
        reverse=True,
    )

    # Generate individual summaries
    saved = []
    for session_id, messages in sorted_sessions[:last_n]:
        if not messages:
            continue

        date = format_date_short(messages[0].get("timestamp", 0), args.tz)
        summary = generate_summary(session_id, messages, args.tz)
        filepath = save_session(session_id, summary, date, sessions_dir)
        saved.append(filepath)
        print(f"[OK] Session {date} ({session_id[:8]}) -> {filepath.name}")

    # Generate latest.md
    latest_content = generate_latest(
        project_sessions,
        max_sessions=args.latest_count,
        tz_offset=args.tz,
    )
    latest_file = sessions_dir / "latest.md"
    sessions_dir.mkdir(parents=True, exist_ok=True)
    with open(latest_file, "w", encoding="utf-8") as f:
        f.write(latest_content)
    print(f"[OK] latest.md updated with last {args.latest_count} sessions")

    print(f"\n[DONE] {len(saved)} summary(ies) saved to {sessions_dir}")


if __name__ == "__main__":
    main()
