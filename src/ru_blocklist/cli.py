"""Local build and ingestion entrypoint."""
import argparse
import json
import tomllib
from contextlib import closing
from pathlib import Path

from .builders import build, compress
from .crawlers.runner import crawl
from .database import connect, ingest
from .models import Observation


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
    crawler = sub.add_parser("crawl")
    crawler.add_argument("--db", type=Path, required=True)
    crawler.add_argument("--sources", type=Path, default=Path("config/sources.toml"))
    crawler.add_argument("--feeds", type=Path, default=Path("config/feeds.toml"))
    crawler.add_argument("--source", action="append", default=[])
    crawler.add_argument("--review", action="store_true", help="explicit local evaluation of disabled sources")
    args = parser.parse_args()
    if args.command == "crawl":
        with closing(connect(args.db)) as conn:
            failures = crawl(conn, args.sources, args.feeds, set(args.source), args.review)
        if failures:
            raise SystemExit(1)
        return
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
