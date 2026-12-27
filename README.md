# Twiggy Genie
Food ordering through MCP: FastAPI commerce API, MCP server (Streamable HTTP), Groq-powered agent and React chat.

## Run
`pip install -r requirements.txt`, put `GROQ_API_KEY=...` in `.env`, then in separate terminals:

    python -m uvicorn backend.main:app --port 8000
    python -m uvicorn mcp_server.server:app --port 8001
    python -m uvicorn agent.genie:app --port 5000
    cd frontend && npm install && npm run dev

## Test token
    POST http://127.0.0.1:8000/api/eval/token
    {"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}
Use it as `Authorization: Bearer <token>` at `http://127.0.0.1:8001/mcp`.
Accounts: `/api/auth/signup`, `/api/auth/login`, `/api/profile` (try them at `/docs`).

## Tests and evals
    python -m pytest -q tests
    python -m evaluations.run_evals

Eval results: paste your real output here. Checks are single-turn heuristics.

## Known limitations
No login screen (API only), no streaming, order memory or live tracking push, delivery distance is measured from the city centre, not deployed.
