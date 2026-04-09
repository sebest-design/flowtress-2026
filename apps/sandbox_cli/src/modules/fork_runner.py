"""
Core fork orchestration logic.

Runs N parallel sandboxes, each executing a Claude Code agent autonomously.
Uses ThreadPoolExecutor for concurrency and collects results as futures complete.
"""

import time
import signal
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional

from .sandbox import create_sandbox, kill_sandbox
from .commands import run_command
from .files import write_file
from .fork_logger import create_fork_logger, ForkLogger

# Project root (4 levels up from this file)
_root_dir = Path(__file__).parent.parent.parent.parent.parent

# Track active sandbox IDs for cleanup on interrupt
_active_sandboxes: List[str] = []
_active_sandboxes_lock = threading.Lock()


def _register_sandbox(sandbox_id: str) -> None:
    """Register a sandbox as active for interrupt cleanup."""
    with _active_sandboxes_lock:
        _active_sandboxes.append(sandbox_id)


def _unregister_sandbox(sandbox_id: str) -> None:
    """Remove a sandbox from the active tracking list."""
    with _active_sandboxes_lock:
        if sandbox_id in _active_sandboxes:
            _active_sandboxes.remove(sandbox_id)


def kill_all_active_sandboxes() -> List[str]:
    """Kill all tracked active sandboxes. Returns list of killed IDs."""
    killed = []
    with _active_sandboxes_lock:
        ids = list(_active_sandboxes)
    for sid in ids:
        try:
            kill_sandbox(sid)
            killed.append(sid)
        except Exception:
            pass
    return killed


def run_fork(
    fork_id: str,
    repo: str,
    branch: str,
    model: str,
    prompt: str,
    template: Optional[str],
    timeout: int,
    envs: Optional[Dict[str, str]],
    logger: ForkLogger,
) -> Dict:
    """
    Run a single fork: create sandbox, clone repo, install Claude Code, execute agent.

    Args:
        fork_id: Unique identifier for this fork
        repo: Git repository URL to clone
        branch: Branch to clone
        model: Claude model name (opus, sonnet, haiku)
        prompt: Task prompt for the agent
        template: E2B sandbox template (or None for default)
        timeout: Per-fork timeout in seconds
        envs: Environment variables dict (must include ANTHROPIC_API_KEY)
        logger: ForkLogger instance for this fork

    Returns:
        Dict with keys: fork_id, status, sandbox_id, output, error, duration
    """
    sandbox_id = None
    start_time = time.time()

    try:
        # Step 1: Create sandbox
        logger.info("Creating E2B sandbox...")
        sbx = create_sandbox(template=template, timeout=timeout, envs=envs)
        sandbox_id = sbx.sandbox_id
        _register_sandbox(sandbox_id)
        logger.info(f"Sandbox created: {sandbox_id}")

        # Step 2: Clone repo
        clone_cmd = f"git clone --branch {branch} {repo} /home/user/project"
        logger.info(f"Cloning repository: {clone_cmd}")
        clone_result = run_command(sandbox_id, clone_cmd, timeout=120)
        if clone_result["exit_code"] != 0:
            error_msg = clone_result["stderr"] or clone_result["stdout"]
            logger.error(f"Git clone failed: {error_msg}")
            return _make_result(fork_id, "failed", sandbox_id, "", f"Git clone failed: {error_msg}", start_time)

        logger.info("Repository cloned successfully")

        # Step 3: Write CLAUDE.sandbox.md into the sandbox
        claude_sandbox_md_path = _root_dir / "CLAUDE.sandbox.md"
        if claude_sandbox_md_path.exists():
            content = claude_sandbox_md_path.read_text()
            write_file(sandbox_id, "/home/user/project/CLAUDE.sandbox.md", content)
            logger.info("Wrote CLAUDE.sandbox.md into sandbox")
        else:
            logger.info("No CLAUDE.sandbox.md found locally, skipping")

        # Step 4: Install Claude Code
        logger.info("Installing Claude Code...")
        install_result = run_command(
            sandbox_id,
            "npm install -g @anthropic-ai/claude-code",
            timeout=180,
        )
        if install_result["exit_code"] != 0:
            error_msg = install_result["stderr"] or install_result["stdout"]
            logger.error(f"Claude Code install failed: {error_msg}")
            return _make_result(fork_id, "failed", sandbox_id, "", f"Install failed: {error_msg}", start_time)

        logger.info("Claude Code installed successfully")

        # Step 5: Execute Claude Code agent
        agent_cmd = (
            f'claude --print --dangerously-skip-permissions --model {model} '
            f'--append-system-prompt "$(cat /home/user/project/CLAUDE.sandbox.md)" '
            f'-p "{prompt}"'
        )
        logger.info(f"Executing agent with model={model}...")
        agent_result = run_command(
            sandbox_id,
            agent_cmd,
            cwd="/home/user/project",
            envs=envs,
            timeout=timeout,
        )

        output = agent_result["stdout"] or ""
        stderr = agent_result["stderr"] or ""

        if agent_result["exit_code"] != 0:
            logger.error(f"Agent exited with code {agent_result['exit_code']}: {stderr}")
            logger.output(output)
            return _make_result(fork_id, "failed", sandbox_id, output, stderr, start_time)

        logger.output(output)
        logger.summary(f"Agent completed successfully ({time.time() - start_time:.1f}s)")

        return _make_result(fork_id, "success", sandbox_id, output, "", start_time)

    except Exception as e:
        error_msg = str(e)
        logger.error(f"Fork failed with exception: {error_msg}")
        return _make_result(fork_id, "error", sandbox_id, "", error_msg, start_time)

    finally:
        # Step 7: Kill sandbox on completion
        if sandbox_id:
            try:
                kill_sandbox(sandbox_id)
                _unregister_sandbox(sandbox_id)
                logger.info(f"Sandbox {sandbox_id} killed")
            except Exception as e:
                logger.error(f"Failed to kill sandbox {sandbox_id}: {e}")


def run_fork_swarm(
    repo: str,
    branch: str,
    forks: int,
    model: str,
    prompt: str,
    template: Optional[str] = None,
    timeout: int = 1800,
    envs: Optional[Dict[str, str]] = None,
) -> List[Dict]:
    """
    Orchestrate N parallel fork executions.

    Args:
        repo: Git repository URL
        branch: Branch to clone
        forks: Number of parallel forks
        model: Claude model name
        prompt: Task prompt for each agent
        template: E2B sandbox template
        timeout: Per-fork timeout in seconds
        envs: Environment variables dict

    Returns:
        List of result dicts, one per fork
    """
    results = []

    # Set up interrupt handler to kill all sandboxes on Ctrl+C
    original_handler = signal.getsignal(signal.SIGINT)

    def _interrupt_handler(signum, frame):
        killed = kill_all_active_sandboxes()
        if killed:
            # Restore original handler so a second Ctrl+C exits immediately
            signal.signal(signal.SIGINT, original_handler)
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, _interrupt_handler)

    try:
        # Create loggers for each fork
        fork_ids = [f"fork-{i + 1}" for i in range(forks)]
        loggers = {fid: create_fork_logger(fid) for fid in fork_ids}

        with ThreadPoolExecutor(max_workers=forks) as executor:
            future_to_fork = {}
            for fork_id in fork_ids:
                future = executor.submit(
                    run_fork,
                    fork_id=fork_id,
                    repo=repo,
                    branch=branch,
                    model=model,
                    prompt=prompt,
                    template=template,
                    timeout=timeout,
                    envs=envs,
                    logger=loggers[fork_id],
                )
                future_to_fork[future] = fork_id

            for future in as_completed(future_to_fork):
                fork_id = future_to_fork[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    results.append(_make_result(
                        fork_id, "error", None, "", str(e), time.time()
                    ))

    finally:
        # Restore original signal handler
        signal.signal(signal.SIGINT, original_handler)

    return results


def _make_result(
    fork_id: str,
    status: str,
    sandbox_id: Optional[str],
    output: str,
    error: str,
    start_time: float,
) -> Dict:
    """Build a standardized result dict for a fork."""
    return {
        "fork_id": fork_id,
        "status": status,
        "sandbox_id": sandbox_id or "N/A",
        "output": output,
        "error": error,
        "duration": round(time.time() - start_time, 1),
    }
