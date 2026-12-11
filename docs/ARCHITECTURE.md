# Architecture

State after Stage 0: skeleton only. No ingestion, storage or model code exists.

- `src/iexf/cli.py`: the single entry point. Only `iexf watch` works; other commands name the stage that builds them.
- `src/iexf/monitor/watch.py`: runs ruff, format check, pyright and pytest on every save and writes `var/watch-status.json`.
- `config/`: `bid_areas.yaml`, `market_rule.yaml`, `states.yaml`, all carrying explicit `verified` flags.
- `tests/fixtures/raw/iex/`: six real IEX pages saved on 2026-12-11.
- Layout, stack and planned components: sections 4 and 5 of `docs/MASTER-PROMPT.md`.

## What changed in Stage 0

- Repository skeleton, tooling, watcher, CI workflow.
- `docs/SOURCES.md` with verified IEX endpoints and parameters.
