from flowpilot.flowpilot import FlowPilotGateway
from flowpilot.schema import Request


def test_policy_selection_behavior():
    tight = Request('r','ci_triage','x',600,180,0.75,700,0.001,True,{'difficulty':0.6})
    gateway = FlowPilotGateway(seed=4)
    response, trace = gateway.complete(tight, 'flowpilot')
    assert response.provider in {'local','gemini','openai'}
    assert trace.policy == 'flowpilot'
    assert trace.attempted_providers


def test_static_cheap_uses_local():
    req = Request('r','rag','x',100,50,0.7,1000,0.01,True,{})
    response, _ = FlowPilotGateway(seed=4).complete(req, 'static_cheap')
    assert response.provider_id == 'local/small-offline'
