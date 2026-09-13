"""One acceptance corpus runs under Python and TypeScript to detect wire drift."""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any, cast

import pytest

from workers.contracts import (
    MAX_DOCUMENT_BYTES,
    ContractValidationError,
    canonical_json,
    configuration_digest,
    load_task_request,
    validate_document,
)

FIXTURES = Path(__file__).resolve().parents[3] / "packages" / "contracts" / "fixtures"
CASES = cast(list[dict[str, Any]], json.loads((FIXTURES / "validation-cases.json").read_text()))


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_shared_validation_case(case: dict[str, Any]) -> None:
    if case["valid"]:
        assert validate_document(case["schema"], case["document"]) is case["document"]
    else:
        with pytest.raises(ContractValidationError):
            validate_document(case["schema"], case["document"])


def test_shared_canonical_digest() -> None:
    expected = json.loads((FIXTURES / "canonical-configuration.json").read_text())
    config = expected["configuration"]
    assert canonical_json(config) == expected["canonical"]
    assert configuration_digest(config) == expected["digest"]
    assert canonical_json(dict(reversed(list(config.items())))) == expected["canonical"]


def test_config_changes_alter_digest_and_reject_operational_fields() -> None:
    config = json.loads((FIXTURES / "render-configuration.valid.json").read_text())
    original = configuration_digest(config)
    config["devicePolicy"] = "OPTIX"
    assert configuration_digest(config) != original
    config["queueArn"] = "queue"
    with pytest.raises(ContractValidationError):
        configuration_digest(config)


@pytest.mark.parametrize(
    "data",
    [b"x" * (MAX_DOCUMENT_BYTES + 1), b"\xff", b"{"],
    ids=["oversized", "invalid-utf8", "malformed"],
)
def test_bounded_utf8_json_decoding(data: bytes) -> None:
    with pytest.raises(ContractValidationError):
        load_task_request(data)


def test_valid_request_bytes() -> None:
    document = load_task_request((FIXTURES / "render-task-request.valid.json").read_bytes())
    assert document["devicePolicy"] == "CPU"


def test_unknown_version_diagnostic_has_no_request_values() -> None:
    with pytest.raises(ContractValidationError) as caught:
        validate_document("render-task-request", {"schemaVersion": 2, "secret": "private-token"})
    assert caught.value.code == "SCHEMA_VERSION_UNSUPPORTED"
    assert "private-token" not in str(caught.value)


@pytest.mark.parametrize(
    "value", [0.1, float("nan"), float("inf"), 9_007_199_254_740_992, object()]
)
def test_nonportable_canonical_values_rejected(value: object) -> None:
    with pytest.raises(TypeError):
        canonical_json(value)


def test_unicode_and_zero_canonicalization() -> None:
    assert canonical_json({"zero": 0, "unicode": "café 🎨"}) == '{"unicode":"café 🎨","zero":0}'


CANONICAL_CASES = cast(
    list[dict[str, Any]], json.loads((FIXTURES / "canonical-values.json").read_text())
)


@pytest.mark.parametrize("case", CANONICAL_CASES, ids=["del-key", "integer-encoding", "unicode"])
def test_shared_canonical_values(case: dict[str, Any]) -> None:
    assert canonical_json(case["value"]) == case["canonical"]


WIRE_CASES = cast(list[dict[str, str]], json.loads((FIXTURES / "wire-cases.json").read_text()))


@pytest.mark.parametrize("case", WIRE_CASES, ids=[case["name"] for case in WIRE_CASES])
def test_shared_wire_rejections(case: dict[str, str]) -> None:
    with pytest.raises(ContractValidationError) as caught:
        load_task_request(base64.b64decode(case["dataBase64"]))
    assert caught.value.code == case["code"]


def test_nonfinite_manifest_value_rejected() -> None:
    frame = json.loads((FIXTURES / "frame-manifest.valid.json").read_text())
    frame["renderSeconds"] = float("nan")
    with pytest.raises(ContractValidationError):
        validate_document("frame-manifest", frame)
