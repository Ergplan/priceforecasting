"""Single entry point for every job: iexf <command>."""

from __future__ import annotations

import argparse
import sys

from iexf.monitor import watch

NOT_BUILT = {
    "ingest": 1,
    "features": 2,
    "backtest": 3,
    "train": 4,
    "forecast": 4,
    "cycle": 6,
    "status": 6,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="iexf")
    sub = parser.add_subparsers(dest="command", required=True)
    watch_parser = sub.add_parser("watch", help="re-run all checks on every save")
    watch_parser.add_argument("--once", action="store_true", help="run the checks once and exit")
    for name, stage in NOT_BUILT.items():
        sub.add_parser(name, help=f"built in Stage {stage}")
    args = parser.parse_args(argv)
    if args.command == "watch":
        return watch.run(once=args.once)
    print(f"iexf {args.command}: built in Stage {NOT_BUILT[args.command]}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
