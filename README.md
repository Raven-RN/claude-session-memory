# claude-session-memory

Give your Claude Code memory between conversations.

## The Problem

Every time you start a new Claude Code conversation, it starts from scratch. It doesn't know what you discussed yesterday, what decisions you made, or what you're working on. You repeat yourself, re-explain context, and lose momentum.

## The Solution

A ready-to-use memory system for Claude Code that makes it:

- **Remember what you did last session** — reads a summary of recent conversations automatically
- **Save context before you leave** — writes structured session summaries so nothing is lost
- **Build long-term memory** — stores decisions, preferences, and project state in organized files

It works by combining two things:

1. **A set of rules you add to your `CLAUDE.md`** — tells Claude how to read and write memory
2. **A Python script** — auto-generates session summaries from Claude Code's conversation history

## Quick Setup (5 minutes)

### Step 1: Copy the memory rules to your CLAUDE.md

Copy the contents of [`claude-md-template.md`](claude-md-template.md) and paste it into your project's `CLAUDE.md` file.

If you don't have a `CLAUDE.md` yet, create one in your project root:

```bash
cp claude-md-template.md /path/to/your/project/CLAUDE.md
```

### Step 2: Copy the script to your project

```bash
cp session_summary.py /path/to/your/project/tools/session_summary.py
```

Or keep it anywhere — just update the path in your `CLAUDE.md`.

### Step 3: Run it once to generate initial summaries

```bash
python session_summary.py --all --project "/path/to/your/project" --tz -3
```

That's it. Next time you start a Claude Code conversation in your project, Claude will read the session history and know what you've been working on.

## What Happens After Setup

### When you START a conversation:

Claude reads `memory/sessions/latest.md` and tells you:
> "In our last session, we set up the API integration and decided to postpone the database migration. Want to continue from there?"

### When you END a conversation:

Claude runs the session summary script and saves what happened — topics discussed, decisions made, where you left off.

### Over time:

Claude builds up memory files about your project, your preferences, and your decisions. Each new conversation starts with full context.

## How the Memory System Works

### Session Summaries (automatic)

The `session_summary.py` script reads Claude Code's conversation history (`~/.claude/history.jsonl`) and generates structured markdown summaries:

```
~/.claude/projects/<your-project>/memory/sessions/
├── latest.md                          # Last 3 sessions (Claude reads this first)
├── session_2026-03-14_a1b2c3d4.md     # Individual session details
├── session_2026-03-15_e5f6g7h8.md
└── session_2026-03-16_i9j0k1l2.md
```

**latest.md** contains a compact summary of your most recent sessions — topics, key messages, duration. This is what Claude reads at the start of each conversation.

### Memory Files (built over time)

The CLAUDE.md template tells Claude to save important information as memory files in `~/.claude/projects/<your-project>/memory/`:

```
memory/
├── MEMORY.md                    # Index of all memories (Claude reads this)
├── sessions/                    # Auto-generated session summaries
│   └── latest.md
├── user_preferences.md          # Your preferences and work style
├── feedback_no_summaries.md     # "Don't summarize at the end of responses"
├── project_api_migration.md     # "We're migrating from REST to GraphQL by March"
└── reference_linear_board.md    # "Bugs are tracked in Linear project X"
```

Each memory file has a type:

| Type | What it stores | Example |
|------|---------------|---------|
| **user** | Your role, preferences, knowledge level | "Senior backend dev, new to React" |
| **feedback** | Corrections to Claude's behavior | "Don't mock the database in tests" |
| **project** | Ongoing work, decisions, deadlines | "API migration due March 15" |
| **reference** | Pointers to external resources | "Bugs tracked in Linear project INGEST" |

### Memory File Format

Each memory file uses simple markdown with frontmatter:

```markdown
---
name: No trailing summaries
description: User prefers terse responses without summarizing what was done
type: feedback
---

Don't summarize what you just did at the end of every response. The user can read the diff.

**Why:** User explicitly asked for terse responses.

**How to apply:** After completing a task, just confirm it's done. No recap.
```

## Script Options

```bash
python session_summary.py                        # Latest session only
python session_summary.py --all                  # All sessions
python session_summary.py --last 5               # Last 5 sessions
python session_summary.py --project "path"       # Filter by project
python session_summary.py --tz -4                # Timezone (supports -4, 5.5, etc.)
python session_summary.py --output ./somewhere   # Custom output dir
python session_summary.py --latest-count 5       # Sessions in latest.md (default: 3)
python session_summary.py --version              # Show version
```

## Requirements

- Python 3.10+ (no external dependencies)
- Claude Code installed and used at least once

## Security Note

Session summaries include your conversation messages. If you've typed sensitive information (API keys, passwords) in Claude Code, those will appear in the generated files.

- Add `sessions/` to your `.gitignore`
- The files are stored locally only — nothing is sent anywhere

## Inspired By

- [claude-mem](https://github.com/thedotmack/claude-mem) — Memory management for Claude Code

## License

MIT
