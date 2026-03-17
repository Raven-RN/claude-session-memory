---
name: No database mocks in tests
description: Integration tests must use real database, never mocks — prior incident with mock/prod divergence
type: feedback
---

Integration tests must hit a real database, not mocks.

**Why:** Last quarter, mocked tests passed but the production migration failed because the mock didn't match real DB behavior.

**How to apply:** When writing or reviewing tests that touch the database, always use a real test database. If someone suggests mocking, remind them of this rule.
