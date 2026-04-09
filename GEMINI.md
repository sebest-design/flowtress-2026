# Flowtress 2026 Project Context

## 🎯 Project Goal
Initialize a high-performance, autonomous front-end tech stack using a cloud-based E2B sandbox to ensure system isolation and zero-permission "roaming" for AI agents.

## 🛠 Active Infrastructure
- **Remote Sandbox (E2B)**: Managed via `apps/sandbox_cli`.
- **Local Sandbox (macOS)**: Managed via `apps/local_sandbox` (Safehouse).
- **Documentation**: Live library docs via **Context7 MCP**.
- **Auth**: API keys stored in local `.env` (ignored by git).

## 📚 2026 Tech Stack Blueprint (Context7 Researched)
- **Build Tool**: Vite 6+
- **Framework**: React 19 (React Compiler, ViewTransition, Activity)
- **Language**: TypeScript 5.8+ (Strict Mode)
- **State/Routing**: TanStack ecosystem (Query v5, Router v1, Table v8)

## ⚠️ Lessons Learned (Avoid These Mistakes)
### E2B & Cloud Execution
- **Paths**: Always use absolute paths like `/home/user/.gemini` inside the E2B sandbox. Relative paths or system root (`/.gemini`) will cause `ENOENT` errors.
- **Config Writing**: When writing JSON to the sandbox via CLI, use **Base64 encoding** to prevent shell quote-stripping from corrupting the JSON.
- **Interactive TTY**: Nested interactive sessions (Gemini inside E2B) can hang. **Fix**: Run `export TERM=xterm-256color && stty sane` before launching the agent.
- **CLI Commands**: 
  - Use `e2b sandbox connect <id>` (or `cn`), NOT `e2b shell`.
  - Pass the key directly: `E2B_API_KEY=... e2b sandbox connect <id>`.

### Gemini CLI Configuration
- **Approval Mode**: `defaultApprovalMode` in `settings.json` must be `auto_edit` or `default`. Setting it to `yolo` in the JSON file will cause a validation error (YOLO is a CLI-only flag).
- **Interactive Launch**: To wake up the cloud agent immediately, use the `-i` (prompt-interactive) flag: `gemini --yolo -i "mission instructions"`.

## 🚀 How to Resume Work correctly
1. **Mac**: `cd /Users/lab/projects/flowtress-2026`
2. **Mac**: `E2B_API_KEY=... e2b sandbox connect <ID>`
3. **Cloud**: `export GEMINI_API_KEY=...`
4. **Cloud**: `gemini --yolo`
