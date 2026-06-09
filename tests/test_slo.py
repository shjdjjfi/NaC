from flowpilot.providers.mock import default_provider_specs
from flowpilot.schema import Request
from flowpilot.slo import SLOManager


def test_slo_estimator():
    spec = default_provider_specs()[-1]
    req = Request('r','rag','x',100,100,0.7,200,0.01,True,{})
    s = SLOManager()
    assert s.estimate_latency_ms(req, spec) == 106
    assert s.fits_slo(req, spec)
    assert not s.slo_met(req, 201)
