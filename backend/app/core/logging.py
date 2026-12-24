"""Structured logging helpers.

Every meaningful log record carries job_id / stage / chunk_index when known so
long-running jobs stay attributable. API keys and prompt bodies are never
logged.
"""

from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar
from pathlib import Path
from typing import Any

_log_context: ContextVar[dict[str, Any] | None] = ContextVar("log_context", default=None)

SENSITIVE_KEYS = {"api_key", "gemini_api_key", "authorization", "password", "database_url"}

# ANSI color codes for console output (Windows Terminal, PowerShell 7+, modern
# terminals all support these; older cmd.exe may show raw codes which is safe).
_COLORS: dict[int, str] = {
    logging.DEBUG: "\x1b[36m",    # cyan
    logging.INFO: "\x1b[32m",     # green
    logging.WARNING: "\x1b[33m",  # yellow
    logging.ERROR: "\x1b[31m",    # red
    logging.CRITICAL: "\x1b[35m", # magenta
}
_RESET = "\x1b[0m"


def set_log_context(**kwargs: Any) -> None:
    """Attach contextual fields (job_id, stage, chunk_index...) to log records."""
    current = dict(_log_context.get() or {})
    current.update({k: v for k, v in kwargs.items() if v is not None})
    _log_context.set(current)


def clear_log_context() -> None:
    # Never store a mutable default in a ContextVar: reset to None instead.
    _log_context.set(None)


def _sanitize(extra: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in extra.items() if k.lower() not in SENSITIVE_KEYS}


class ContextFilter(logging.Filter):
    """Injects the current context fields into every record."""

    def filter(self, record: logging.LogRecord) -> bool:
        for key, value in _sanitize(dict(_log_context.get() or {})).items():
            if not hasattr(record, key):
                setattr(record, key, value)
        return True


class JsonFormatter(logging.Formatter):
    """Compact JSON logs: easy to grep while debugging long jobs."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("job_id", "stage", "chunk_index", "event", "model", "worker_id"):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


class PlainFileFormatter(logging.Formatter):
    """One plain-text line per record (no JSON braces), full date, e.g.

        2026-12-21 20:22:54 INFO     app.worker.loop: worker_started worker_id=worker-1
    """

    def format(self, record: logging.LogRecord) -> str:
        base = (
            f"{self.formatTime(record, '%Y-%m-%d %H:%M:%S')} "
            f"{record.levelname:<8} {record.name}: {record.getMessage()}"
        )
        context_keys = ("job_id", "stage", "chunk_index", "event", "model", "worker_id")
        context = " ".join(
            f"{key}={getattr(record, key)}" for key in context_keys if getattr(record, key, None) is not None
        )
        line = f"{base}  {context}" if context else base
        if record.exc_info:
            line += "\n" + self.formatException(record.exc_info)
        return line


def _repo_root() -> Path | None:
    """Best-effort repository root (the folder that holds backend/ and frontend/)."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "backend").is_dir() and (parent / "frontend").is_dir():
            return parent
    return None


def default_log_dir() -> Path:
    root = _repo_root()
    return (root / "logs") if root is not None else (Path.cwd() / "logs")


class LineRotatingFileHandler(logging.Handler):
    """Writes ``app.log`` and rotates by LINE COUNT, not size.

    When the active file would exceed ``max_lines`` it is renamed to the next
    free ``app<N>.log`` sibling (app1.log, app2.log, ...) and a fresh ``app.log``
    is created. Existing archives are never overwritten or deleted.
    """

    def __init__(self, log_dir: str | Path, filename: str = "app.log", max_lines: int = 20_000) -> None:
        super().__init__(level=logging.NOTSET)
        self.log_dir = Path(log_dir)
        self.filename = filename
        self.max_lines = max(1, int(max_lines))
        self.log_dir.mkdir(parents=True, exist_ok=True)
        stem, dot, suffix = filename.partition(".")
        self._stem = stem
        self._suffix = f".{suffix}" if dot else ""
        self.path = self.log_dir / self.filename
        self._line_count = self._count_lines()
        self._stream = self.path.open("a", encoding="utf-8", newline="\n")

    def _count_lines(self) -> int:
        if not self.path.exists():
            return 0
        try:
            with self.path.open("rb") as handle:
                return sum(1 for _ in handle)
        except OSError:
            return 0

    def _archive_path(self, index: int) -> Path:
        return self.log_dir / f"{self._stem}{index}{self._suffix}"

    def _rotate(self) -> None:
        try:
            self._stream.close()
        except Exception:  # noqa: BLE001 - rotation must not crash the app
            pass
        index = 1
        while self._archive_path(index).exists():
            index += 1
        self.path.replace(self._archive_path(index))
        self._line_count = 0
        self._stream = self.path.open("a", encoding="utf-8", newline="\n")

    def emit(self, record: logging.LogRecord) -> None:
        try:
            text = self.format(record)
            added = text.count("\n") + 1
            if self._line_count + added > self.max_lines:
                self._rotate()
            self._stream.write(text + "\n")
            self._stream.flush()
            self._line_count += added
        except Exception:
            self.handleError(record)

    def close(self) -> None:
        try:
            self._stream.close()
        finally:
            super().close()


class ConsoleFormatter(logging.Formatter):
    """Human-friendly development formatter with color-coded log levels."""

    def format(self, record: logging.LogRecord) -> str:
        color = _COLORS.get(record.levelno, "")
        level_name = f"{color}{record.levelname:<7}{_RESET}"
        base = f"{self.formatTime(record, '%H:%M:%S')} {level_name} {record.name:<28} {record.getMessage()}"
        context_keys = ("job_id", "stage", "chunk_index", "event")
        context = " ".join(
            f"{key}={getattr(record, key)}" for key in context_keys if getattr(record, key, None) is not None
        )
        line = f"{base}  {context}" if context else base
        if record.exc_info:
            line += "\n" + self.formatException(record.exc_info)
        return line


def configure_logging(
    level: str = "INFO",
    *,
    json_logs: bool = False,
    log_dir: str | Path | None = None,
    log_max_lines: int | None = None,
) -> None:
    """Configure the root logger once at application startup.

    Every record goes to stdout AND to ``<log_dir>/app.log`` (plain text,
    rotated by line count: app.log -> app1.log -> app2.log ...). File logging
    is best-effort: if the file cannot be opened the app keeps running with
    console logging only.
    """
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter() if json_logs else ConsoleFormatter())
    handler.addFilter(ContextFilter())
    handlers: list[logging.Handler] = [handler]

    try:
        from app.core.config import settings

        resolved_dir = Path(log_dir or settings.log_dir) if (log_dir or settings.log_dir) else default_log_dir()
        max_lines = log_max_lines or settings.log_max_lines
        file_handler = LineRotatingFileHandler(resolved_dir, "app.log", max_lines)
        file_handler.setFormatter(PlainFileFormatter())
        file_handler.addFilter(ContextFilter())
        handlers.append(file_handler)
    except Exception as exc:  # noqa: BLE001 - file logging must never break startup
        print(f"logging: file logging disabled: {exc}", file=sys.stderr)

    root = logging.getLogger()
    root.handlers = handlers
    root.setLevel(level.upper())

    # These libraries are chatty at INFO level.
    for noisy in ("httpx", "httpcore", "asyncio", "sqlalchemy.engine.Engine"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
