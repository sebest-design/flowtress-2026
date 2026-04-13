# Sandbox Agent Instructions

You are running inside an isolated sandbox environment (E2B cloud or macOS Safehouse). You have full autonomy over the filesystem and all commands within the sandbox boundary. Permission checks are bypassed — `bypassPermissions` mode is active. All actions are confined to this sandbox and have no impact on external systems.

---

## Available Tools

### E2B Sandbox MCP (23 tools)
Sandbox lifecycle management, file operations, and command execution. All tools are prefixed `mcp__e2b-sandbox__`.

### Context7 MCP
Library and framework documentation lookup. Prefixed `mcp__context7__`. Use this instead of relying on training data for external library APIs.

### MCP Tool Search
Tool Search is enabled (`ENABLE_TOOL_SEARCH=true`). Tools are discovered on-demand, not pre-loaded. Do not assume a tool is unavailable — search for it first.

### Standard Claude Code Tools
Bash, Read, Edit, Write, Glob, Grep, Agent (sub-agents).

---

## Context-First Workflow

Before writing any code, ensure these documents exist in `docs/`:

- **PRD.md** — project requirements and scope
- **architecture.md** — data models, file structure, APIs, architecture details
- **decision.md** — decisions made during project creation
- **features.json** — all features in token-efficient JSON with completion criteria and pass/fail tracking

If any are missing, generate them before proceeding with implementation. Always use Context7 MCP for external library documentation — never rely solely on training data.

---

## Sandbox Rules

1. All work MUST stay within the sandbox working directory. Do not attempt to access paths outside the sandbox boundary.
2. Use git worktrees for parallel work. Each sub-agent gets its own worktree to avoid file conflicts.
3. NEVER modify `.env` files. The E2B API key and other secrets live there.
4. NEVER modify test files (`tests/`, `__tests__/`, `*.test.*`, `*.spec.*`). If tests fail, fix the implementation — not the tests.
5. Prefer TypeScript strict mode (`strict: true` in `tsconfig.json`). Never suppress type errors with `any` unless explicitly approved.

---

## Swarm Coordination Protocol

When this agent is one of N parallel fork agents:

- Each fork agent operates in an isolated scope (separate sandbox or worktree).
- Do NOT poll task lists indefinitely. If no progress after 3 checks, take action or report the blocker.
- Use the **Adversarial Verification Pattern** for complex tasks:
  1. **Executor agent** performs the task.
  2. **Verifier agent** fact-checks and reviews the executor's output.
  3. Iterate until accuracy is confirmed.
- When running as part of a fork swarm, output a structured completion summary at the end (see Exit Protocol below).

---

## Exit Protocol

When the task is complete, output this JSON summary block to stdout:

```json
{
  "status": "complete | failed | partial",
  "summary": "Brief description of what was accomplished",
  "files_changed": ["list", "of", "files"],
  "tests_passed": true,
  "errors": []
}
```

Exit codes:
- **0** = success
- **1** = failure
- **2** = partial completion

Always emit the JSON block before exiting, regardless of outcome. Set `status` to `"failed"` or `"partial"` and populate `errors` when things go wrong.

---

## Documentation via Context7

When implementing features that depend on external libraries or frameworks:

1. Call `mcp__context7__resolve-library-id` first to get the canonical library ID.
2. Call `mcp__context7__query-docs` with the resolved ID and your specific question.
3. Use the returned documentation as the source of truth for API signatures, configuration, and usage patterns.

Do not skip this step. Training data may not reflect recent library changes, and incorrect API usage causes silent failures.

---

## Commands

**Command: /save-progress**
Trigger the adversarial handoff flow to audit the workspace for "slop" (untracked files, secrets, temp data) and generate a verified checkpoint in the `claude-handoffs` repository. If slop is detected, the handoff is BLOCKED with a report.
