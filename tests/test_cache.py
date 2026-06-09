from flowpilot.cache import ExactPromptCache
from flowpilot.schema import ProviderResponse, Request


def req(prompt='Hello world'):
    return Request('r1','rag',prompt,10,10,0.7,1000,0.01,True,{})


def resp():
    return ProviderResponse('p','m','ok',10,5,100,0.001,0.8,True)


def test_cache_hit_miss_and_ttl():
    c = ExactPromptCache(ttl_seconds=10)
    assert c.get(req(), now=0) is None
    c.put(req(), resp(), now=1)
    hit = c.get(req('  hello   world '), now=2)
    assert hit is not None and hit.cache_hit and hit.cost_usd == 0.0
    assert c.get(req(), now=20) is None
    assert c.hits == 1 and c.misses == 2
