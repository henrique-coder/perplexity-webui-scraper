"""Package-scoped logging configuration and diagnostic helpers."""

from __future__ import annotations

from logging import (
    CRITICAL,
    DEBUG,
    WARNING,
    FileHandler,
    Formatter,
    Handler,
    NullHandler,
    StreamHandler,
    getLogger,
)
from threading import RLock
from typing import TYPE_CHECKING, Any, Literal, TypeVar


if TYPE_CHECKING:
    from os import PathLike


_E = TypeVar("_E", bound=BaseException)
_package_logger = getLogger("perplexity_webui_scraper")
_package_logger.addHandler(NullHandler())
_package_logger.propagate = False
_package_logger.setLevel(CRITICAL + 1)
_lock = RLock()
_owned_handler: Handler | None = None
logger = getLogger(__name__)


def configure_logging(
    level: Literal["disabled", "debug", "info", "warning", "error", "critical"] = "disabled",
    log_file: str | PathLike[str] | None = None,
) -> None:
    """Replace only the package-owned handler, leaving host handlers untouched."""
    global _owned_handler  # noqa: PLW0603

    with _lock:
        handler: Handler | None = None

        if level != "disabled":
            handler = FileHandler(log_file, mode="a", encoding="utf-8") if log_file is not None else StreamHandler()
            handler.setLevel(level.upper())
            handler.setFormatter(
                Formatter("%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d | %(message)s")
            )

        previous = _owned_handler

        if previous is not None:
            _package_logger.removeHandler(previous)
            previous.close()

        _owned_handler = handler
        _package_logger.setLevel(level.upper() if handler is not None else CRITICAL + 1)

        if handler is not None:
            _package_logger.addHandler(handler)


def log_request(method: str, url: str, *, params: dict[str, Any] | None = None, body_size: int | None = None) -> None:
    """Log request metadata at DEBUG level."""
    logger.debug("HTTP %s %s | params=%s body_size=%s", method, url, params, body_size)


def log_response(method: str, url: str, status_code: int, *, elapsed_ms: float | None = None) -> None:
    """Log response metadata at DEBUG or WARNING level."""
    level = DEBUG if status_code < 400 else WARNING
    elapsed_fmt = f"{elapsed_ms:.2f}" if elapsed_ms is not None else "N/A"
    logger.log(level, "HTTP %s %s | status=%s elapsed_ms=%s", method, url, status_code, elapsed_fmt)


def log_retry(attempt: int, max_attempts: int, exception: BaseException | None, wait_seconds: float) -> None:
    """Log a retry without exposing exception details."""
    exc_name = type(exception).__name__ if exception is not None else "None"
    logger.warning("Retry %s/%s | exception=%s wait=%.2fs", attempt, max_attempts, exc_name, wait_seconds)


def _sanitized_error(error: _E) -> _E:
    """Drop original exception references before exposing a translated error."""
    error.__cause__ = None
    error.__context__ = None
    error.__suppress_context__ = True

    return error
