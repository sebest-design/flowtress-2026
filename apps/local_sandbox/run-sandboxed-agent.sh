#!/bin/bash
# run-sandboxed-agent.sh
# Executes Gemini CLI in a secure macOS sandbox.

PROFILE_PATH="apps/local_sandbox/profiles/flowtress.sb"

# Verify profile exists
if [ ! -f "$PROFILE_PATH" ]; then
    echo "Error: Sandbox profile not found at $PROFILE_PATH"
    exit 1
fi

# Determine if YOLO mode should be used
APPROVAL_MODE="auto_edit"
if [[ "$*" == *"--yolo"* ]] || [[ "$*" == *"-y"* ]]; then
    APPROVAL_MODE="yolo"
    # Remove --yolo/-y from args before passing to gemini
    ARGS=$(echo "$*" | sed 's/--yolo//g' | sed 's/-y//g')
else
    ARGS="$*"
fi

echo "🚀 Starting Sandboxed Agent (Mode: $APPROVAL_MODE)..."
echo "🔒 Profile: $PROFILE_PATH"

# Run Gemini CLI inside sandbox-exec
# Note: Use gemini-headless or just gemini depending on preference
# We use --approval-mode to allow the agent to roam freely in the sandbox.
sandbox-exec -f "$PROFILE_PATH" gemini --approval-mode="$APPROVAL_MODE" $ARGS
