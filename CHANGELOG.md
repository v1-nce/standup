# Changelog

This changelog is maintained by the Standup team.

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

The package version is 0.2.1 per `pyproject.toml`. There is no recorded release history to draw on,
so no earlier sections are reconstructed here; changes are recorded per release from this point on.

### Added

- Added the `standup` CLI entry point, which serves the app on `http://127.0.0.1:8000`, opens a
  browser tab, and accepts `--port` and `--no-browser`.
- Added the index / gather / select / present pipeline: resources are parsed and cached once,
  gathered into candidates, scored, then rendered as a deck.
- Added content-hash index caching with tree-sitter symbols, a hand-written PageRank over the import
  graph, git history read via subprocess, and text extracted from PDF, DOCX, XLSX and PPTX files.
- Added prefixed resource ids, so two resources cannot collide on a path and the set ranks once.
- Added six weighted selection signals (affinity, churn, recency, centrality, emphasis, memory),
  min-max normalised, with a Maximal Marginal Relevance shortlist for diversity.
- Added the provider seam in `src/standup/core/llm/` over Anthropic, Gemini and any
  OpenAI-compatible endpoint, selected by one `MODEL_API_KEY` and auto-detected from its shape.
- Added the agent loop with deterministic `keep` and `write` commands, and groundedness validation
  that refuses a slide naming anything the index does not contain.
- Added the HTTP API over projects, context attachment, chat, job polling and the deck, including
  `.pptx` download and selection edits.
- Added the GUI in `ui/`: a Next.js static export staged into `src/standup/web/`, with API types
  generated from the backend's OpenAPI schema.
- Added the benchmark harness in `benchmarks/`, measuring cost, latency, memory and selection
  quality with explicit scenario boundaries and JSON reports.
- Added CI on Python 3.12 and 3.13 running ruff, pytest and `standup --help`, plus a `ui` job on
  Node 22 running lint, tests and build.
- Added one-line installers `install.sh` and `install.ps1`.

### Changed

- Changed the `tree-sitter-language-pack` dependency to a pinned `==1.14.0`, because 1.14.1 ships no
  pre-built parsers for windows-x86_64 and fails at parse time.
- Changed the MMR `LAMBDA` to 0.95 after measuring it against three quality-benchmark cases,
  where 0.7 dropped average recall from 30% to 14%.

### Fixed

- Fixed the MMR scale: relevance is normalised to 0-1 before `LAMBDA` is applied, so diversity had
  been acting on under 6% of the intended range.
- Fixed groundedness checking of code calls, which caught a bare `verify()` but let `verify(token)`
  through unchecked.
- Fixed resource attachment refusing mid-index, now queued per project on a serialising lock.
- Fixed provider detection ordering, matching `sk-ant-` before the `sk-` prefix OpenAI-compatible
  gateways also use.

### Removed

- Removed the file browser and the machine file-dialog attach path; nothing platform-specific
  remains in the package.
- Removed the networkx dependency in favour of the hand-written PageRank and MMR.
- Removed the briefs stage and the empty seam holding its place.
