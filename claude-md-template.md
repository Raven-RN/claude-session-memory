# Memory & Continuity Rules for Claude Code

> Copy this entire file into your project's CLAUDE.md (or append to an existing one).
> Replace the placeholder paths with your actual project path.
> These rules tell Claude how to maintain memory between conversations.

---

## Memory and Session Continuity

### Golden rule: NEVER end a conversation without saving context

Before the user leaves or the conversation ends, ALWAYS:
1. Save a session summary to memory (`memory/sessions/`) with: date, topics, decisions, next steps
2. Update relevant memories (project, feedback, user) if anything new was decided
3. Run `python tools/session_summary.py --all --project "YOUR_PROJECT_PATH"` to update latest.md

### When STARTING a new conversation, ALWAYS:
1. Read the file `memory/sessions/latest.md` to get context from recent sessions
2. Check if there are relevant memories in `MEMORY.md`
3. Briefly inform the user what was done in the last sessions

### Session summary script
- Path: `tools/session_summary.py`
- Reads `~/.claude/history.jsonl` and generates automatic summaries
- Updates `memory/sessions/latest.md` with the last 3 sessions
- Run whenever a session ends or when you need context

---

## Memory Types

Save important information as memory files in the project memory directory.
Each file uses this format:

```markdown
---
name: Memory name
description: One-line description (used to decide relevance in future conversations)
type: user | feedback | project | reference
---

Memory content here.

**Why:** The reason this matters.

**How to apply:** When and how to use this information.
```

### Types:

| Type | When to save | Example |
|------|-------------|---------|
| **user** | Learning about the user's role, preferences, knowledge | "User is a senior backend dev, new to React" |
| **feedback** | User corrects your behavior or approach | "Don't mock the database — use real DB in tests" |
| **project** | Ongoing work, decisions, deadlines, goals | "API migration due March 15, driven by compliance" |
| **reference** | Pointers to external resources | "Bugs tracked in Linear project INGEST" |

### Rules for saving memories:
- Save proactively when you learn something relevant — don't wait to be asked
- Keep MEMORY.md as an index with links to individual files (never write content directly in MEMORY.md)
- Don't save things derivable from code, git history, or existing documentation
- Don't save trivial or ephemeral information
- Update or remove memories that become outdated
- Check for existing memories before creating duplicates

---

## What NOT to save as memory

- Code patterns, architecture, file paths — read the code instead
- Git history — use `git log` / `git blame`
- Debugging solutions — the fix is in the code
- Anything already in CLAUDE.md
- Temporary task details that only matter for the current conversation
