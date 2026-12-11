"""Logging setup with secret redaction."""

from __future__ import annotations

import logging
import re


def configure_logging(*, verbose: bool = False) -> None:
    """Install logging filters that redact API keys from URLs."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        force=True,
    )
    redactor = _SecretRedactFilter()
    for handler in logging.getLogger().handlers:
        handler.addFilter(redactor)


class _SecretRedactFilter(logging.Filter):
    _patterns = (
        re.compile(r"(apiKey=)([^&\s]+)", re.I),
        re.compile(r"(key=)([^&\s]+)", re.I),
        re.compile(r"(GOOGLE_MAPS_API_KEY=)(\S+)", re.I),
        re.compile(r"(SENSIBO_API_KEY=)(\S+)", re.I),
    )

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
        except Exception:
            return True
        redacted = msg
        for pattern in self._patterns:
            redacted = pattern.sub(r"\1••••", redacted)
        if redacted != msg:
            record.msg = redacted
            record.args = ()
        return True
