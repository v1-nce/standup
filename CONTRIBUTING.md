# Contributing

Standup turns whatever you need to present into a slide deck. [README.md](README.md) is the product
case. This file is how to get it running, and how a change gets in.

The engineering contract behind the conventions at the bottom is `CLAUDE.md`, the instruction file
the maintainers and their coding agents work from. It is git-ignored, so it may not be in your
checkout; the summary below is what a pull request is judged against.

## Requirements

| | |
|---|---|
| Python 3.12+ | CI runs 3.12 and 3.13 |
| Node 22 | The GUI. CI pins 22 |
| npm | `corepack enable` needs admin rights on the dev machine, so pnpm is not used here |
| git | The index reads commit history by shelling out to `git` |

No Docker, no database server, no vector store. A change that needs one of them has the wrong shape.

## Install

```sh
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"            # runtime + pytest, pytest-asyncio, ruff
standup --help                     # confirms the entry point
```

Model config is read from `~/.standup/.env`; [.env.example](.env.example) is the template.
Indexing a project needs no key at all. Writing slides does: set `MODEL_API_KEY`, or point
`MODEL_BASE_URL` at a local OpenAI-compatible server (Ollama, LM Studio, vLLM) with
`LLM_PROVIDER=openai`.

## Run

**The product is one Python process.** `standup` serves the API and the built GUI from
`http://127.0.0.1:8000` and opens a browser:

```sh
standup
standup --port 8123 --no-browser
```

With no GUI built yet, the same command serves the API only and says so.

**The GUI** is [ui/](ui/) — Next.js, static export, no server of its own:

```sh
cd ui
npm ci
npm run dev          # http://localhost:3000, expects the API on :8000
npm test             # vitest
npm run lint         # eslint
npm run build        # export, then stage into src/standup/web/
```

`npm run build` is what ships: it writes the static export into `src/standup/web/`, which the
Python package serves. That directory is generated and git-ignored — never edit it by hand.

## Checks

CI is [.github/workflows/ci.yml](.github/workflows/ci.yml), two jobs. Run both locally before you
push; they are the definition of green.

```sh
ruff check src tests
python -m pytest -q
standup --help
```

```sh
cd ui && npm ci && npm run lint && npm test && npm run build
```

**Every non-trivial change leaves a check behind** — the smallest thing that fails if the logic
breaks. A bug found by hand becomes a kept test in the same change, or it has no way to announce
that it came back.

## Benchmarks

`benchmarks/` measures the analysis core directly, never over HTTP — if it cannot run without a web
server, the layering is wrong. There are two runners; [benchmarks/README.md](benchmarks/README.md)
holds the measurement contract, and is worth reading before you compare any two numbers:

```sh
python -m benchmarks.benchmark --help    # cost, latency, memory
python -m benchmarks.quality --help      # selection quality against labelled cases
```

**Working agreement:** any change touching selection is re-measured against the benchmark and the
delta reported, including when the change looks obviously good. A quality gain that doubles cost is
a decision to surface, not a win to claim.

## Where things live

| Path | Owns |
|---|---|
| `src/standup/core/` | The analysis core: index, gather, selection, present, the agent loop, projects. Imports nothing from FastAPI or the web layer |
| `src/standup/core/llm/` | One client per provider, one seam above them |
| `src/standup/api/` | FastAPI — projects, context, decks, jobs |
| `src/standup/cli.py` | The `standup` command |
| `ui/` | GUI source: components, hooks, pages |
| `src/standup/web/` | The built GUI, staged by `npm run build`. Generated, git-ignored |
| `tests/` | The backend suite |
| `benchmarks/` | Cost, latency, memory and quality harnesses |

## Conventions

- **One home per concept.** A threshold, a prompt, a schema lives in exactly one place; a second
  copy is a bug, not a cache.
- **Boundaries are contracts, not conventions.** The core stays independent of FastAPI; the frontend
  reaches the backend only through generated types. `ui/app/api/schema.d.ts` is produced by
  `openapi-typescript` from the running backend's `/openapi.json` — no npm script wraps that yet, so
  run it directly. A hand-written interface mirroring a Pydantic model is a bug.
- **Extension is addition.** A new signal, renderer or language is a new file plus one line in its
  registry. If it needs edits in five files, the seam is missing — build the seam first.
- **Comments explain why, never what.** No section banners, no `Args:`/`Returns:` blocks duplicating
  type hints. If a comment is needed to say what the code does, rename things until it isn't.
- **Delete what you replace**, and narrow instead of casting — no `as`, no `# type: ignore`, no
  `any` where a real check will do.
- **No new dependency without naming what it replaces.** The exclusion list in `CLAUDE.md` is
  load-bearing.
- **Report what was verified, not what ought to work.** "Tests pass" requires having run them. A
  caveat attached after shipping is a defect; a trade-off surfaced before the decision is the job.

## Pull requests

1. **One concept per PR.** A diff that fixes a bug and refactors a module is two PRs.
2. Both CI jobs run locally and green.
3. The description says what you ran and what it returned, and names what you did not verify.
4. Grep every caller before you fix a function — a fix at one of five call sites is a fix 20% of the
   time. Land it where the callers converge.
5. User-visible changes get a line under `## [Unreleased]` in [CHANGELOG.md](CHANGELOG.md).

## License

By contributing you agree your contribution is licensed under the [MIT License](LICENSE).
