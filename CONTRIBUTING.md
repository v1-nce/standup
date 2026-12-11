# Contributing

How to get Standup running, and what a change has to pass. [CLAUDE.md](CLAUDE.md) is the project's
instruction file — read it before non-trivial work. It holds the stack decisions, the deliberately
excluded dependencies, the structure rules, and the open questions nobody has settled yet.

## Requirements

Python 3.12+, and Node 22 for the GUI. Slides need a model — one API key, or a local
OpenAI-compatible server. Everything up to and including indexing runs without one.

## Backend

```sh
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Put a key in `~/.standup/.env` (`MODEL_API_KEY=`); a repo `.env` is read too.
The template, [.env.example](.env.example), lists the optional settings: `MODEL_NAME`,
`MODEL_BASE_URL`, `LLM_PROVIDER`, the request bounds, and `DATA_DIR`. The provider is inferred
from the key's shape — `sk-ant-` Anthropic, `AIza` Gemini, `sk-` OpenAI-compatible — and
`LLM_PROVIDER` overrides it.

Run it:

```sh
standup                          # http://127.0.0.1:8000, opens a browser tab
standup --port 9000 --no-browser
```

The GUI is served from `src/standup/web/`. When that directory does not exist, the same process
serves the API only and prints how to build it.

## GUI

```sh
cd ui
npm ci
npm run dev                      # http://localhost:3000, expects the API on :8000
npm run build                    # static export, staged into src/standup/web/
```

`next dev` is cross-origin, which is the only reason CORS allows `localhost:3000`. The shipped
app is same-origin and never uses it.

`ui/app/api/schema.d.ts` is generated from the backend's OpenAPI schema and never hand-edited.
Regenerate it in the same change that alters an API model:

```sh
cd ui && npx openapi-typescript http://127.0.0.1:8000/openapi.json -o app/api/schema.d.ts
```

## Checks

The same commands run in CI ([.github/workflows/ci.yml](.github/workflows/ci.yml)), against Python
3.12 and 3.13:

```sh
ruff check src tests
python -m pytest -q
standup --help
cd ui && npm run lint && npm test && npm run build
```

Every non-trivial change leaves a check behind — the smallest thing that fails if the logic
breaks. A bug found by hand becomes the test that stays, or it comes back unnoticed.

## Benchmarks

The analysis core is a library, and the benchmark calls it directly, never over HTTP:

```sh
python -m benchmarks.quality     # selection quality against human-made decks
python -m benchmarks.benchmark   # cost, latency and memory per deck
```

`benchmarks/README.md` holds the measurement contract and the comparability rules. A change to
`src/standup/core/selection/` is measured before and after, one signal at a time, and the delta is
reported. A quality gain that doubles cost is a trade to surface, not a win to claim.

## Before your first change

- The analysis core (`src/standup/core/`) imports nothing from FastAPI or the web layer. A change
  that needs otherwise has the layering wrong.
- One home per concept: a rule, a threshold, a prompt, a schema lives in exactly one place. Found in
  two, one of them is a bug.
- Don't add a dependency without naming what it replaces.
- Comments say why, never what. Rationale belongs in `CLAUDE.md`, not a header comment that drifts.
- Report what was verified, not what ought to work. "Tests pass" requires having run them.
