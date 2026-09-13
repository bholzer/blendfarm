"""Validate worker documents against the repository's canonical JSON Schemas."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any, cast

from jsonschema import Draft7Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

SCHEMA_VERSION = 1
MAX_DOCUMENT_BYTES = 1_048_576
SCHEMAS_DIRECTORY = Path(__file__).resolve().parents[2] / "packages" / "contracts" / "schemas"
SCHEMA_NAMES = frozenset(
    {
        "render-task-request",
        "render-configuration",
        "frame-manifest",
        "task-summary",
        "error-envelope",
    }
)


class ContractValidationError(ValueError):
    """An incompatible or invalid wire document, without including sensitive values."""

    def __init__(self, code: str, message: str, issues: tuple[str, ...] = ()) -> None:
        super().__init__(message)
        self.code = code
        self.issues = issues


def _read_schema(name: str) -> dict[str, Any]:
    return cast(dict[str, Any], json.loads((SCHEMAS_DIRECTORY / f"{name}.schema.json").read_text()))


@lru_cache(maxsize=1)
def _registry() -> Registry[Any]:
    registry: Registry[Any] = Registry()
    for name in sorted(SCHEMA_NAMES | {"common"}):
        schema = _read_schema(name)
        Draft7Validator.check_schema(schema)
        registry = registry.with_resource(
            schema["$id"], Resource.from_contents(schema, default_specification=DRAFT7)
        )
    return registry


@lru_cache(maxsize=8)
def _validator(name: str) -> Draft7Validator:
    return Draft7Validator(_read_schema(name), registry=_registry())


def assert_schema_version(document: object) -> None:
    """Require an explicit supported integer version before interpreting fields."""
    if not isinstance(document, dict) or "schemaVersion" not in document:
        raise ContractValidationError("SCHEMA_VALIDATION_FAILED", "schemaVersion is required.")
    version = document["schemaVersion"]
    if isinstance(version, bool) or version != SCHEMA_VERSION:
        raise ContractValidationError("SCHEMA_VERSION_UNSUPPORTED", "Unsupported schemaVersion.")


def validate_document(name: str, document: object) -> dict[str, Any]:
    """Return the unchanged document after validation; never coerce or remove fields."""
    if name not in SCHEMA_NAMES:
        raise ContractValidationError("SCHEMA_VERSION_UNSUPPORTED", "Unknown document schema.")
    if name != "error-envelope":
        assert_schema_version(document)
    _require_finite_numbers(document)
    errors = tuple(_validator(name).iter_errors(document))
    if errors:
        issues = tuple(f"/{'/'.join(map(str, error.path))}: {error.validator}" for error in errors)
        raise ContractValidationError(
            "SCHEMA_VALIDATION_FAILED", f"Invalid {name} document.", issues
        )
    return cast(dict[str, Any], document)


def _require_finite_numbers(value: object) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ContractValidationError("SCHEMA_VALIDATION_FAILED", "JSON numbers must be finite.")
    if isinstance(value, dict):
        for item in value.values():
            _require_finite_numbers(item)
    if isinstance(value, list):
        for item in value:
            _require_finite_numbers(item)


def load_task_request(data: bytes) -> dict[str, Any]:
    """Read bounded UTF-8 JSON. A request digest must be verified by the caller first."""
    if len(data) > MAX_DOCUMENT_BYTES:
        raise ContractValidationError("SCHEMA_VALIDATION_FAILED", "Request exceeds 1 MiB.")
    try:
        document: object = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as error:
        raise ContractValidationError(
            "SCHEMA_VALIDATION_FAILED", "Request must be UTF-8 JSON."
        ) from error
    try:
        return validate_document("render-task-request", document)
    except RecursionError as error:
        raise ContractValidationError(
            "SCHEMA_VALIDATION_FAILED", "Request nesting exceeds supported bounds."
        ) from error


WORKER_EXIT_CODES = cast(
    dict[str, int], json.loads((SCHEMAS_DIRECTORY / "worker-exit-codes.json").read_text())
)
