from __future__ import annotations

from abc import ABC, abstractmethod

from flowpilot.schema import ProviderResponse, ProviderSpec, Request


class Provider(ABC):
    def __init__(self, spec: ProviderSpec):
        self.spec = spec

    @property
    def provider_id(self) -> str:
        return self.spec.provider_id

    @abstractmethod
    def complete(self, request: Request, request_index: int = 0) -> ProviderResponse:
        raise NotImplementedError
