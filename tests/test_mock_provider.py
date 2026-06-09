from flowpilot.providers.mock import build_mock_providers
from flowpilot.schema import Request


def test_mock_provider_deterministic_behavior():
    req = Request('r','rag','prompt',100,80,0.7,1000,0.01,True,{'difficulty':0.5})
    p1 = build_mock_providers(seed=123)[1]
    p2 = build_mock_providers(seed=123)[1]
    assert p1.complete(req, 0).to_dict() == p2.complete(req, 0).to_dict()
