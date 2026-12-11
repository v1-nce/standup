# Contributing

How to set up, run and contribute. [CLAUDE.md](CLAUDE.md) is this project's instruction file — read
it first: it carries the framing, the stack decisions, and the code rules summarised below.

## Prerequisites

- **Python 3.12 or newer** — CI runs 3.12 and 3.13.
- **Node 22** for anything under `ui/`. Nothing in the Python package needs it.

## Get the code

```sh
git clone https://github.com/v1-nce/standup.git
cd standup
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

The `dev` extra provides pytest, pytest-asyncio and ruff. Plain `venv` + pip and `npm`: `uv` and
`pnpm` are the intent recorded in [CLAUDE.md](CLAUDE.md), and neither is in use.

## Run the app

```sh
standup                # opens http://127.0.0.1:8000
standup --no-browser   # the same, without opening a tab
standup --port 9000    # another port
```

It runs FastAPI under uvicorn and serves the GUI in `src/standup/web/`; empty means API only.

### The model key

Indexing needs no model; writing slides does. Set `MODEL_API_KEY` in `~/.standup/.env`
(`%USERPROFILE%\.standup\.env` on Windows), in the shape [.env.example](.env.example) shows. One
key is enough for Anthropic, Gemini or OpenAI — the provider is auto-detected from its shape. A
gateway or local server (OpenRouter, Groq, Ollama, LM Studio, vLLM) also needs `MODEL_BASE_URL`
and `MODEL_NAME`, plus `LLM_PROVIDER=openai` when there is no key.

## Work on the GUI

`ui/` is Next.js with a static export. Not a second service — it compiles into the Python package.

```sh
cd ui
npm ci
npm run dev      # http://localhost:3000, expects the API on :8000
npm run lint     # eslint
npm test         # vitest run
npm run build    # next build, then stage into ../src/standup/web
```

`npm run build` stages the export into `src/standup/web/`, so a GUI change stays invisible to
`standup` until you run it. Start the API first.

## Checks

CI ([.github/workflows/ci.yml](.github/workflows/ci.yml)) runs these and nothing else: the
`package` job's first four from the root on Python 3.12 and 3.13, then the `ui` job in `ui/`.

```sh
pip install -e ".[dev]"
ruff check src tests
python -m pytest -q
standup --help

cd ui
npm ci && npm run lint && npm test && npm run build
```

## Tests

`tests/`, one file per area. pytest is configured in [pyproject.toml](pyproject.toml):
`testpaths = ["tests"]` and `asyncio_mode = "auto"`, so async tests need no marker.

```sh
python -m pytest -q                            # everything
python -m pytest tests/test_selection.py       # one file, or -k for one test
```

Every non-trivial change leaves a check behind — the smallest thing that fails if the logic breaks.

## Benchmarks

```sh
python -m benchmarks.quality
python -m benchmarks.benchmark
```

Both measure the analysis core directly, never over HTTP, and take `--help` and `--json`
([benchmarks/README.md](benchmarks/README.md)). A change touching selection is re-measured.

## Conventions

CLAUDE.md carries the reasoning. The ones that decide most pull requests:

- **The orchestrator owns the request** — the only model entry point; nothing outside
  `src/standup/core/llm/` knows which provider is active.
- **No dependency without naming what it replaces.** The excluded list is load-bearing: no vector
  DB, embeddings, chunking or RAG; no LangChain or LangGraph; no Postgres, Redis or Celery; no
  headless browser; no Docker. Licence is part of the choice — PDF text is `pypdf`, not PyMuPDF,
  because AGPL-3.0 is unacceptable beside a paid subscription.
- **The analysis core stays independent of FastAPI and the web layer**; the benchmark imports the
  library, not a running server.
- **Frontend types are generated** from the backend schema (`ui/app/api/schema.d.ts`). A
  hand-written interface mirroring a Pydantic model is a bug.
- **One home per concept, and delete what you replace** — no dead code, nothing kept just in case.
- **No `as`, `# type: ignore` or `any`**, and a docstring only where the signature isn't enough.
- **Claims are honest.** "Tests pass" requires having run them, and a caveat is a defect: fix it,
  or cut the scope until the sentence is unnecessary.
- **Open questions are not yours to decide** — the canonical list ends CLAUDE.md. Don't pick one
  silently to unblock yourself; ask.

## Submitting a pull request

- One focused change. A fix and a refactor are two pull requests.
- The checks above pass, including the `ui` job when the GUI changes.
- Say what you ran and what you measured. A trade named after shipping is a caveat; named
  before it is the job — if quality is bought with cost, latency or memory, name the numbers.
