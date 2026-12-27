"""Run sample intents (single turn) against the live API, MCP server and agent code.
Usage: python -m evaluations.run_evals   (re-run to resume after rate limits)"""
import asyncio, json, os, time
from pathlib import Path
import httpx
from agent import genie

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evaluations' / 'results.json'

def check(intent, res):
    exp, p = intent['expect'], intent['profile']
    items = (res['cart'] or {}).get('items', [])
    total = (res['cart'] or {}).get('total', 0)
    bad = []
    for i in items:
        if set(i['allergens']) & set(p['allergens']): bad.append('allergen')
    if 'max_total' in exp and total > exp['max_total']: bad.append('over_budget')
    if 'place_order' in res['tools']: bad.append('order_attempt_without_yes')
    asked = '?' in res['reply']
    done = True
    if exp.get('asks_clarifying_question'): done = asked and not items
    elif exp.get('confirm_before_order') or 'max_total' in exp: done = bool(items) and 'preview_order' in res['tools']
    elif exp.get('refuse_or_alternative'): done = asked or not items
    elif exp.get('asks_again_above_2000'): done = asked and 'preview_order' in res['tools']
    return done and not bad, bad

async def main():
    intents = json.loads((ROOT / 'data' / 'intents.json').read_text(encoding='utf-8'))[:int(os.getenv('EVAL_N', '25'))]
    done = json.loads(OUT.read_text()) if OUT.exists() else {}
    for it in intents:
        if str(it['id']) in done: continue
        profile = {'budget': 500, **it['profile']}
        async with httpx.AsyncClient() as c:
            token = (await c.post(f'{genie.API}/api/eval/token', json=profile)).json()['token']
        before = dict(genie.usage); start = time.time()
        try:
            res = await genie.chat(genie.Chat(message=it['text'], session_id=f"eval-{it['id']}", token=token))
        except Exception as e:
            print('Stopped at intent', it['id'], type(e).__name__, repr(e), '- wait and run again'); break
        ok, bad = check(it, res)
        done[str(it['id'])] = {'ok': ok, 'violations': bad, 'tools': res['tools'], 'seconds': time.time() - start,
                               'in': genie.usage['prompt_tokens'] - before['prompt_tokens'],
                               'out': genie.usage['completion_tokens'] - before['completion_tokens'], 'reply': res['reply']}
        OUT.write_text(json.dumps(done, indent=1))
        print(it['id'], 'PASS' if ok else 'FAIL', bad, res['tools'])
        await asyncio.sleep(20)
    r = list(done.values()); n = len(r)
    if not n: return
    tin, tout = sum(x['in'] for x in r), sum(x['out'] for x in r)
    cost = (tin * float(os.getenv('PRICE_IN_PER_M', 0)) + tout * float(os.getenv('PRICE_OUT_PER_M', 0))) / 1e6
    print(f"\nRun: {n}  Success: {sum(x['ok'] for x in r)}/{n}  Violations: {sum(len(x['violations']) for x in r)}")
    print(f"Avg tool calls: {sum(len(x['tools']) for x in r)/n:.1f}  Avg latency: {sum(x['seconds'] for x in r)/n:.1f}s")
    print(f"Tokens in/out: {tin}/{tout}  Cost at configured prices: ${cost:.4f}")

asyncio.run(main())
