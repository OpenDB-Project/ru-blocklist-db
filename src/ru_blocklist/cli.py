"""Local build and ingestion entrypoint."""
import argparse
import json
import tomllib
from pathlib import Path
from contextlib import closing

from .database import connect, ingest
from .models import Observation
from .builders import build, compress


def main() -> None:
    parser = argparse.ArgumentParser(prog="ru-blocklist")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "ingest", "build"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--db", type=Path, required=True)
        if name == "ingest":
            cmd.add_argument("--input", type=Path, required=True)
        if name == "build":
            cmd.add_argument("--output", type=Path, required=True)
            cmd.add_argument("--sources", type=Path, default=Path("config/sources.toml"))
            cmd.add_argument("--compress", action="store_true")
    args = parser.parse_args()
    if args.command == "build":
        config = tomllib.loads(args.sources.read_text())
        allowed = {s["id"] for s in config["source"] if s.get("redistributable") is True}
        build(args.db, args.output, allowed)
        if args.compress:
            compress(args.output)
        return
    with closing(connect(args.db)) as conn, conn:
        if args.command == "ingest":
            with args.input.open(encoding="utf-8") as lines:
                for number, line in enumerate(lines, 1):
                    if line.strip():
                        try:
                            ingest(conn, Observation(**json.loads(line)))
                        except (TypeError, ValueError) as exc:
                            raise ValueError(f"line {number}: {exc}") from exc


if __name__ == "__main__":
    main()
