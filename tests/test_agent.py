import asyncio
from agent.genie import run_tool, is_yes

def test_place_order_is_gated():
    sent = []
    async def call(name, args):
        sent.append((name, args)); return {'ok': True}
    base = {'pending': None, 'high': False}
    for s in ({**base, 'yes': False, 'ready': 'abc'}, {**base, 'yes': True, 'ready': None}):
        assert 'error' in asyncio.run(run_tool(s, 'place_order', {'confirmation_id': 'x'}, call))
    assert not sent
    asyncio.run(run_tool({**base, 'yes': True, 'ready': 'abc'}, 'place_order', {}, call))
    assert sent == [('place_order', {'confirmation_id': 'abc'})]
    assert is_yes('Yes!') and not is_yes('yes but swap the paneer')
