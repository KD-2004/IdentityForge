"""Structured JSON logging with correlation ID propagation and secret redaction."""

from __future__ import annotations

import contextvars
import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

correlation_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar(
    "correlation_id", default="system"
)

SENSITIVE_KEYS = {"password", "secret", "token", "private_key", "unicodepwd", "credential"}
SECRET_VALUE_RE = re.compile(r"(Bearer\s+[A-Za-z0-9._\-]+|password=[^\s&]+)", re.IGNORECASE)


def redact_dict(data: Any) -> Any:
    if isinstance(data, dict):
        sanitized: dict[str, Any] = {}
        for k, v in data.items():
            if any(sk in k.lower() for sk in SENSITIVE_KEYS):
                sanitized[k] = "[REDACTED]"
            else:
                sanitized[k] = redact_dict(v)
        return sanitized
    if isinstance(data, list):
        return [redact_dict(item) for item in data]
    if isinstance(data, str):
        return SECRET_VALUE_RE.sub("[REDACTED]", data)
    return data


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "service": "identity360",
            "correlation_id": correlation_id_ctx.get(),
            "logger": record.name,
            "message": SECRET_VALUE_RE.sub("[REDACTED]", record.getMessage()),
        }
        if hasattr(record, "extra_data"):
            payload["extra"] = redact_dict(record.extra_data)
        return json.dumps(payload, default=str)


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("identity360")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
