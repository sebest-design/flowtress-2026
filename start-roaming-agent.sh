#!/bin/bash
# start-roaming-agent.sh
# Launches Gemini CLI in YOLO mode for the current project sandbox.

# 1. Determine the project root
PROJECT_ROOT=$(pwd -P)
echo "🚀 Starting Roaming Agent in: $PROJECT_ROOT"
echo "⚠️  APPROVAL MODE: YOLO (All tool calls will be auto-approved!)"

# 2. Run Gemini CLI
# Note: This uses the host's gemini installation but with project-specific settings.
# The user's clone repo is safe because even destructive actions can be reverted.
gemini --approval-mode=yolo "$@"
