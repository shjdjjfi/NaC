from flowpilot.budget import BudgetManager
from flowpilot.providers.mock import default_provider_specs
from flowpilot.schema import Request


def test_budget_estimator():
    spec = default_provider_specs()[0]
    req = Request('r','rag','x',1000,1000,0.7,5000,0.05,True,{})
    b = BudgetManager()
    assert abs(b.estimate_cost(req, spec) - 0.04) < 1e-9
    assert b.fits_budget(req, spec)
    req.budget_usd = 0.001
    assert not b.fits_budget(req, spec)
