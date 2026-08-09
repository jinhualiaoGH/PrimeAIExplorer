from __future__ import annotations

from typing import Iterable, Protocol, runtime_checkable

from .execution_contracts import DispatchResult, ExecutionRequest


@runtime_checkable
class CampaignWaveDispatcher(Protocol):
    def dispatch_wave(
        self,
        requests: tuple[ExecutionRequest, ...],
    ) -> Iterable[DispatchResult]:
        """Dispatch one logical execution wave.

        The implementation may complete requests in any physical order.
        K3 canonicalizes returned results by graph identity.
        """
        ...


class CallableWaveDispatcher:
    def __init__(self, fn):
        self._fn = fn

    def dispatch_wave(
        self,
        requests: tuple[ExecutionRequest, ...],
    ):
        return self._fn(requests)
