# Contributing

How to get a clean checkout running, the loop you iterate in, and where the code lives. Product
framing is in [README.md](README.md); architecture and the rules that govern a change are in
[CLAUDE.md](CLAUDE.md).

Maintained by the Standup team.

## Backend setup

Python 3.12 or newer; `pyproject.toml` declares `requires-python = ">=3.12"`.

```sh
python3 --version
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

The `dev` extra is pytest, pytest-asyncio and ruff, and the install is editable. venv and pip are
what this repo uses. There is no Docker anywhere, and nothing here needs one.

## Running it

```sh
standup
```

The `standup` command is declared under `[project.scripts]` in [pyproject.toml](pyproject.toml) and
implemented in [src/standup/cli.py](src/standup/cli.py). It serves http://127.0.0.1:8000 and opens a
browser tab. `--port PORT` serves elsewhere, `--no-browser` skips the tab, and `standup --help`
lists both — CI runs it, so a broken CLI fails the build.

With no model key configured it prints the three ways to supply one and carries on: indexing works
without a model. Without a built GUI it serves the API only and says so.

## Configuration

Model config lives in the home directory, so it survives reinstalls.

```sh
mkdir -p ~/.standup
cp .env.example ~/.standup/.env
```

On Windows the same file is `%USERPROFILE%\.standup\.env`. Set `MODEL_API_KEY`; the provider is
inferred from the key's shape, so one key covers Anthropic, Gemini and OpenAI. Never commit a key —
`.gitignore` excludes `.env*` and keeps only `.env.example`.

| Variable | Default | Purpose |
|---|---|---|
| `MODEL_API_KEY` | empty | The only key you normally set. |
| `MODEL_BASE_URL` | the provider's endpoint | Any OpenAI-compatible endpoint: OpenAI, OpenRouter, Groq, Ollama, LM Studio, vLLM. |
| `LLM_PROVIDER` | inferred | Provider override. A local server with no key also needs `LLM_PROVIDER=openai`. |
| `MODEL_NAME` | the provider default | The model to call. An unknown id passes through unchanged. |
| `DATA_DIR` | `~/.standup` | Where projects, chat, decks and indexes live. Absolute path. |
| `LLM_MAX_TOKENS`, `LLM_MAX_CONCURRENCY`, `LLM_TIMEOUT_SECONDS` | 8192, 8, 120 | Request bounds. |

[src/standup/config.py](src/standup/config.py) also reads `.env` from the repository root.

## The GUI

[ui/](ui/) is Next.js (App Router) with React and TypeScript. CI builds it on Node 22.

```sh
cd ui
npm ci            # from ui/package-lock.json
npm run dev       # http://localhost:3000, expects the API on :8000
npm run lint      # eslint
npm test          # vitest run
npm run build     # next build, then stage the export into src/standup/web/
```

`npm run build` is `next build && npm run stage`: the export in `out/` is copied into
`src/standup/web/`, which is gitignored and ships inside the package. That is why an end user needs
one command — the Python process serves the files itself.

- CORS allows the `next dev` origin on port 3000 only. The shipped app is same-origin.
- `ui/app/api/schema.d.ts` is generated from http://127.0.0.1:8000/openapi.json by
  `openapi-typescript`. Change the Pydantic model in `src/standup/api/`, then regenerate.

## Checks before a PR

The same commands as [.github/workflows/ci.yml](.github/workflows/ci.yml). The backend job runs on
Python 3.12 and 3.13; the UI job runs on Node 22.

```sh
ruff check src tests
python -m pytest -q
standup --help
```

```sh
cd ui && npm run lint && npm test && npm run build
```

Every non-trivial change leaves a check behind: the smallest test that fails if the logic breaks.

## Where things live

| Path | What it is |
|---|---|
| [src/standup/](src/standup/) | The Python package. Installable, and the only thing that ships. |
| [src/standup/api/](src/standup/api/) | FastAPI app and routers. `app.py` mounts the built GUI from `src/standup/web/`. |
| [src/standup/core/](src/standup/core/) | Index, gather, selection, present, the agent loop, the provider seam. No FastAPI imports. |
| [tests/](tests/) | pytest suite. `testpaths = ["tests"]`, `asyncio_mode = "auto"`. |
| [ui/](ui/) | GUI source — `app/` for pages, components and hooks, `__tests__/` for Vitest. |
| [benchmarks/](benchmarks/) | Two runners: `python -m benchmarks.benchmark` and `python -m benchmarks.quality`. See its README. |
| [public/](public/) | Images used by README.md. |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | The checks above. |
