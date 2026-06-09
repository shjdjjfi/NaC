from .flowpilot import FlowPilotPolicy
from .retry_only import RetryOnlyPolicy
from .router_only import RouterOnlyPolicy
from .static_cheap import StaticCheapPolicy
from .static_fast import StaticFastPolicy
from .static_strong import StaticStrongPolicy

ALL_POLICIES = [StaticStrongPolicy, StaticCheapPolicy, StaticFastPolicy, RetryOnlyPolicy, RouterOnlyPolicy, FlowPilotPolicy]


def make_policy(name: str):
    for cls in ALL_POLICIES:
        if cls.name == name:
            return cls()
    raise KeyError(f"unknown policy {name}")
