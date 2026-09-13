"""Deterministic configuration hashes for the integer-only configuration domain."""

from __future__ import annotations

import hashlib
import json

from .validation import validate_document

MAX_SAFE_INTEGER = 9_007_199_254_740_991


def _canonical_object(value: dict[object, object]) -> str:
    if not all(isinstance(key, str) and key.isascii() for key in value):
        raise TypeError("Canonical configuration keys must be ASCII strings.")
    entries = sorted((str(key), item) for key, item in value.items())
    return (
        "{"
        + ",".join(
            f"{json.dumps(key, ensure_ascii=False)}:{canonical_json(item)}" for key, item in entries
        )
        + "}"
    )


def canonical_json(value: object) -> str:
    """Serialize supported JSON values; reject floats and nonportable Unicode."""
    if value is None or isinstance(value, bool):
        return json.dumps(value)
    if isinstance(value, str):
        value.encode("utf-8", errors="strict")
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (int, float)) and abs(value) <= MAX_SAFE_INTEGER and int(value) == value:
        return str(int(value))
    if isinstance(value, list):
        return "[" + ",".join(canonical_json(item) for item in value) + "]"
    if isinstance(value, dict):
        return _canonical_object(value)
    raise TypeError("Canonical documents only support JSON values and safe integer numbers.")


def configuration_digest(configuration: object) -> str:
    """Hash output-affecting settings, excluding placement and attempt policy."""
    validated = validate_document("render-configuration", configuration)
    canonical = canonical_json(validated).encode("utf-8")
    return "sha256:" + hashlib.sha256(canonical).hexdigest()
