---
name: API migration to GraphQL
description: REST to GraphQL migration in progress, deadline 2026-03-15, driven by mobile team requirements
type: project
---

Migrating from REST to GraphQL. Deadline: 2026-03-15.

**Why:** Mobile team needs real-time subscriptions that REST can't efficiently support. CTO approved the migration on 2026-02-01.

**How to apply:** All new endpoints should be GraphQL. Don't add new REST endpoints. Existing REST endpoints stay until all clients have migrated.
