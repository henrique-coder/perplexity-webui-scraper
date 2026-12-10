"""Library logging must not alter the embedding application's sinks."""

from concurrent.futures import ThreadPoolExecutor
from logging import getLogger
from pathlib import Path
from subprocess import run
from sys import executable

from perplexity_webui_scraper._internal.logging import configure_logging, log_retry


def test_import_and_configuration_preserve_host_handlers() -> None:
    script = """
from logging import StreamHandler, getLogger
host = getLogger("host")
handler = StreamHandler()
host.addHandler(handler)
from perplexity_webui_scraper._internal.logging import configure_logging
configure_logging("info")
configure_logging("disabled")
host.warning("host survives")
assert handler in host.handlers
"""
    result = run([executable, "-c", script], capture_output=True, text=True, check=False)

    assert result.returncode == 0, result.stderr
    assert "host survives" in result.stderr


def test_default_package_warning_is_quiet_on_stderr() -> None:
    script = """
from logging import getLogger
from perplexity_webui_scraper._internal.logging import log_retry
getLogger("perplexity_webui_scraper.test").warning("quiet warning")
log_retry(1, 2, ValueError("sensitive"), 0.1)
"""
    result = run([executable, "-c", script], capture_output=True, text=True, check=False)

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""


def test_file_reconfiguration_and_safe_warnings(tmp_path: Path) -> None:
    first = tmp_path / "first.log"
    second = tmp_path / "second.log"
    logger = getLogger("perplexity_webui_scraper.test")

    try:
        configure_logging("debug", first)
        configure_logging("debug", first)
        logger.info("one message")
        log_retry(1, 2, ValueError("private marker"), 0.1)
        configure_logging("warning", second)
        logger.info("filtered message")
        logger.warning("second message")
        configure_logging("disabled")
        logger.warning("disabled message")
    finally:
        configure_logging("disabled")

    first_text = first.read_text()
    second_text = second.read_text()
    assert first_text.count("one message") == 1
    assert "private marker" not in first_text
    assert "ValueError" in first_text
    assert "second message" in second_text
    assert "filtered message" not in second_text
    assert "disabled message" not in second_text


def test_concurrent_configuration_does_not_duplicate_handlers(tmp_path: Path) -> None:
    path = tmp_path / "concurrent.log"
    logger = getLogger("perplexity_webui_scraper.test")

    try:
        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(lambda _: configure_logging("info", path), range(40)))

        logger.info("exactly once")
    finally:
        configure_logging("disabled")

    assert path.read_text().count("exactly once") == 1
