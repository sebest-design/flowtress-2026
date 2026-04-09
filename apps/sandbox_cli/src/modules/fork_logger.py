"""
Thread-safe per-fork logging system.

Each fork gets its own log file under sandboxes/logs/<fork-id>/.
Uses threading.Lock for atomic writes across concurrent forks.
"""

import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# Global lock shared across all ForkLogger instances for atomic file writes
_write_lock = threading.Lock()

# Project root (4 levels up from this file: modules -> src -> sandbox_cli -> apps -> root)
_root_dir = Path(__file__).parent.parent.parent.parent.parent


class ForkLogger:
    """Thread-safe logger for a single fork instance."""

    def __init__(self, fork_id: str, log_dir: Optional[Path] = None):
        self.fork_id = fork_id
        self.log_dir = log_dir or (_root_dir / "sandboxes" / "logs" / fork_id)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_dir / "fork.log"
        self._entries = []

    def _write(self, level: str, message: str) -> None:
        """Write a log entry atomically."""
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        entry = f"[{timestamp}] [{self.fork_id}] [{level}] {message}"
        with _write_lock:
            self._entries.append(entry)
            with open(self.log_file, "a") as f:
                f.write(entry + "\n")

    def info(self, message: str) -> None:
        """Log an informational message."""
        self._write("INFO", message)

    def error(self, message: str) -> None:
        """Log an error message."""
        self._write("ERROR", message)

    def output(self, message: str) -> None:
        """Log command output."""
        self._write("OUTPUT", message)

    def summary(self, message: str) -> None:
        """Log a summary message."""
        self._write("SUMMARY", message)

    @property
    def entries(self) -> list:
        """Return a copy of all log entries."""
        with _write_lock:
            return list(self._entries)


def create_fork_logger(fork_id: str, log_dir: Optional[Path] = None) -> ForkLogger:
    """
    Factory function to create a configured ForkLogger instance.

    Args:
        fork_id: Unique identifier for the fork
        log_dir: Optional override for log directory

    Returns:
        Configured ForkLogger instance
    """
    return ForkLogger(fork_id, log_dir=log_dir)
