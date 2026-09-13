"""Small, testable Cycles device adapter without a bpy dependency."""

from __future__ import annotations

from typing import Protocol


class Device(Protocol):
    name: str
    type: str
    use: bool


class CyclesPreferences(Protocol):
    compute_device_type: str
    devices: list[Device]

    def refresh_devices(self) -> None: ...


class DeviceUnavailableError(RuntimeError):
    """Requested GPU policy cannot be satisfied; CPU fallback is never permitted."""


def choose_backend(preferences: CyclesPreferences, backend: str) -> list[str]:
    preferences.compute_device_type = backend
    preferences.refresh_devices()
    selected: list[str] = []
    for device in preferences.devices:
        device.use = device.type == backend
        if device.use:
            selected.append(device.name)
    if not selected:
        raise DeviceUnavailableError(f"No usable {backend} GPU is visible")
    return selected


def select_device(policy: str, preferences: CyclesPreferences | None = None) -> dict[str, object]:
    if policy == "CPU":
        return {"backend": "CPU", "devices": ["CPU"]}
    if policy not in {"OPTIX", "OPTIX_WITH_CUDA_FALLBACK"} or preferences is None:
        raise DeviceUnavailableError("Unsupported device policy or missing Cycles preferences")
    backends = ["OPTIX", "CUDA"] if policy == "OPTIX_WITH_CUDA_FALLBACK" else ["OPTIX"]
    for backend in backends:
        try:
            return {"backend": backend, "devices": choose_backend(preferences, backend)}
        except (RuntimeError, TypeError, ValueError):
            continue
    raise DeviceUnavailableError(f"No GPU satisfies {policy}; CPU fallback is prohibited")
