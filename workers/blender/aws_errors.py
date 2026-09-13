"""Keep deterministic AWS configuration failures out of automatic render retries."""

from __future__ import annotations

import re

from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError, NoRegionError

from workers.blender.models import Outcome, WorkerError

MISSING_INPUT_CODES = {"NoSuchKey", "NoSuchVersion", "NotFound", "404"}
CONFIGURATION_CODES = {
    "AccessDenied",
    "AccessDeniedException",
    "UnauthorizedOperation",
    "InvalidAccessKeyId",
    "SignatureDoesNotMatch",
    "UnrecognizedClientException",
    "NoSuchBucket",
    "ResourceNotFoundException",
    "InvalidObjectState",
    "InvalidRequest",
    "InvalidArgument",
}


def classify_aws_error(error: ClientError | BotoCoreError) -> WorkerError:
    if isinstance(error, (NoCredentialsError, NoRegionError)):
        return WorkerError(
            Outcome.INCOMPATIBLE_RUNTIME, "AWS credentials or region are unavailable"
        )
    if not isinstance(error, ClientError):
        return WorkerError(Outcome.TRANSIENT_IO, "AWS transport or credential retrieval failed")
    raw_code = str(error.response.get("Error", {}).get("Code", "Unknown"))
    code = raw_code if re.fullmatch(r"[A-Za-z0-9]{1,80}", raw_code) else "Unknown"
    if code in MISSING_INPUT_CODES:
        return WorkerError(Outcome.INVALID_SCENE, f"Exact input object is unavailable: AWS {code}")
    if code in CONFIGURATION_CODES:
        return WorkerError(
            Outcome.INCOMPATIBLE_RUNTIME, f"Check installation configuration: AWS {code}"
        )
    if code == "EntityTooLarge":
        return WorkerError(Outcome.RESOURCE_EXHAUSTED, "Artifact exceeds the S3 transfer limit")
    return WorkerError(Outcome.TRANSIENT_IO, f"AWS request failed: {code}")
