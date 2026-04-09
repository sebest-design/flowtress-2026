#!/bin/bash
# test-sandbox-read.sh
# Verifies that sandbox-exec is correctly restricting access.

PROFILE_PATH="apps/local_sandbox/profiles/flowtress.sb"

echo "Checking access to ~/.ssh/id_rsa (should be DENIED)..."
if sandbox-exec -f "$PROFILE_PATH" ls ~/.ssh/id_rsa 2>/dev/null; then
    echo "❌ FAILED: Sandbox did NOT block access to SSH keys!"
else
    echo "✅ SUCCESS: Sandbox blocked access to SSH keys."
fi

echo "Checking access to current project (should be ALLOWED)..."
if sandbox-exec -f "$PROFILE_PATH" ls flowtress/README.md >/dev/null 2>&1; then
    echo "✅ SUCCESS: Sandbox allowed access to project files."
else
    echo "❌ FAILED: Sandbox blocked access to project files!"
fi
