from __future__ import annotations

from typing import Protocol, runtime_checkable

from kernel.exceptions import ValidationError


@runtime_checkable
class CampaignStateBackend(Protocol):
    def write_bytes(
        self,
        locator: str,
        data: bytes,
    ) -> None:
        ...

    def read_bytes(
        self,
        locator: str,
    ) -> bytes:
        ...


class InMemoryCampaignStateBackend:
    def __init__(self) -> None:
        self._data: dict[str, bytes] = {}

    def write_bytes(
        self,
        locator: str,
        data: bytes,
    ) -> None:
        if not isinstance(locator, str) or not locator:
            raise ValidationError(
                "locator must be non-empty."
            )
        if not isinstance(data, (bytes, bytearray)):
            raise ValidationError(
                "checkpoint data must be bytes."
            )
        self._data[locator] = bytes(data)

    def read_bytes(
        self,
        locator: str,
    ) -> bytes:
        try:
            return self._data[locator]
        except KeyError as exc:
            raise ValidationError(
                "campaign checkpoint locator not found."
            ) from exc
