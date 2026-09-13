"""Bounded JSON log records; Blender's stdout never drives artifact acceptance."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from typing import Any


def log(event: str, **fields: Any) -> None:
    """Avoid request contents, credentials, and unbounded subprocess output."""
    record = {"timestamp": datetime.now(UTC).isoformat(), "event": event, **fields}
    sys.stdout.write(json.dumps(record, separators=(",", ":"), default=str) + "\n")
    sys.stdout.flush()
