#!/bin/bash
set -e

# ==========================================================================
# start-claude-agent.sh
# Launches Claude Code for the flowtress-2026 project sandbox.
# Supports sandboxed execution, permission bypass, headless mode, and
# custom prompts/models.
# ==========================================================================

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd -P)"
SANDBOX_PROFILE="apps/local_sandbox/profiles/flowtress-claude.sb"
SANDBOX_INSTRUCTIONS="CLAUDE.sandbox.md"

# --- Defaults ---
USE_SANDBOX=false
SKIP_PERMISSIONS=false
BYPASS_PERMISSIONS=false
MODEL="sonnet"
PROMPT=""
PRINT_MODE=true
EXTRA_ARGS=()

# --- Parse Arguments ---
while [[ $# -gt 0 ]]; do
    case "$1" in
        --sandbox)
            USE_SANDBOX=true
            shift
            ;;
        --skip-permissions)
            SKIP_PERMISSIONS=true
            shift
            ;;
        --bypass)
            BYPASS_PERMISSIONS=true
            shift
            ;;
        --prompt)
            PROMPT="$2"
            shift 2
            ;;
        --model)
            MODEL="$2"
            shift 2
            ;;
        --print)
            PRINT_MODE=true
            shift
            ;;
        --no-print)
            PRINT_MODE=false
            shift
            ;;
        *)
            EXTRA_ARGS+=("$1")
            shift
            ;;
    esac
done

# --- Source .env for E2B_API_KEY if available ---
if [ -f "$PROJECT_ROOT/.env" ]; then
    set -a
    source "$PROJECT_ROOT/.env"
    set +a
fi

# --- Build Claude Command ---
CMD=("claude")

# Model
CMD+=("--model" "$MODEL")

# Print (headless) mode
if [ "$PRINT_MODE" = true ]; then
    CMD+=("--print")
fi

# Permission flags
if [ "$SKIP_PERMISSIONS" = true ]; then
    CMD+=("--dangerously-skip-permissions")
fi

if [ "$BYPASS_PERMISSIONS" = true ]; then
    CMD+=("--permission-mode" "bypassPermissions")
fi

# Append sandbox instructions from CLAUDE.sandbox.md
if [ -f "$PROJECT_ROOT/$SANDBOX_INSTRUCTIONS" ]; then
    CMD+=("--append-system-prompt-file" "$PROJECT_ROOT/$SANDBOX_INSTRUCTIONS")
fi

# Prompt
if [ -n "$PROMPT" ]; then
    CMD+=("-p" "$PROMPT")
fi

# Pass through any extra arguments
if [ ${#EXTRA_ARGS[@]} -gt 0 ]; then
    CMD+=("${EXTRA_ARGS[@]}")
fi

# --- Report Launch Configuration ---
echo "=== Claude Code Agent Launcher ==="
echo "  Project:     $PROJECT_ROOT"
echo "  Model:       $MODEL"
echo "  Print mode:  $PRINT_MODE"

if [ "$USE_SANDBOX" = true ]; then
    echo "  Sandbox:     ON ($SANDBOX_PROFILE)"
fi
if [ "$SKIP_PERMISSIONS" = true ]; then
    echo "  Permissions: SKIP (--dangerously-skip-permissions)"
elif [ "$BYPASS_PERMISSIONS" = true ]; then
    echo "  Permissions: BYPASS (--permission-mode bypassPermissions)"
else
    echo "  Permissions: default"
fi
if [ -n "$PROMPT" ]; then
    echo "  Prompt:      ${PROMPT:0:80}..."
fi
echo "=================================="

# --- Execute ---
cd "$PROJECT_ROOT"

if [ "$USE_SANDBOX" = true ]; then
    if [ ! -f "$SANDBOX_PROFILE" ]; then
        echo "Error: Sandbox profile not found at $PROJECT_ROOT/$SANDBOX_PROFILE"
        exit 1
    fi
    exec sandbox-exec -f "$SANDBOX_PROFILE" "${CMD[@]}"
else
    exec "${CMD[@]}"
fi
