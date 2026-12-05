"""Independent feed transactions and persistent last-success state."""
import hashlib
import json
import sqlite3
import time
import tomllib
from pathlib import Path

from ..database import ingest
from ..models import Observation
from .http import Download, fetch
from .plain import Feed, parse


def record(conn: sqlite3.Connection, feed: Feed, result: Download, now: int) -> str:
    previous = conn.execute(
        "SELECT digest,snapshot_at,records FROM crawl_state WHERE feed=?", (feed.id,)
    ).fetchone()
    if result.body is None:
        if previous is None:
            raise ValueError("304 without prior snapshot")
        with conn:
            conn.execute("UPDATE crawl_state SET checked_at=? WHERE feed=?", (now, feed.id))
        return "unchanged"
    targets = parse(result.body, feed.format)
    canonical = json.dumps([(t.kind, t.value) for t in targets], separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    changed = previous is None or previous[0] != digest
    snapshot_at = max(now, previous[1] + 1) if changed and previous else (
        now if changed else previous[1])
    if feed.archive_at is not None:
        if previous is not None and changed:
            raise ValueError("pinned archive unexpectedly changed")
        snapshot_at = feed.archive_at
    with conn:
        conn.execute("""INSERT INTO feed_metadata(feed, archived) VALUES (?,?)
                     ON CONFLICT(feed) DO UPDATE SET archived=excluded.archived""",
                     (feed.id, int(feed.archive_at is not None)))
        if changed:
            for target in targets:
                ingest(conn, Observation(
                    feed.source, feed.id + ":" + target.kind + ":" + target.value,
                    target.kind, target.value, feed.evidence, feed.status, snapshot_at,
                    country="RU", scope="unknown", reference=feed.url,
                ))
            conn.execute("INSERT INTO crawl_snapshots(feed,source,digest,fetched_at,records) VALUES (?,?,?,?,?)",
                         (feed.id, feed.source, digest, now, len(targets)))
        conn.execute("""INSERT INTO crawl_state(feed,source,digest,etag,last_modified,snapshot_at,checked_at,records)
                     VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(feed) DO UPDATE SET
                     source=excluded.source,digest=excluded.digest,etag=excluded.etag,
                     last_modified=excluded.last_modified,snapshot_at=excluded.snapshot_at,
                     checked_at=excluded.checked_at,records=excluded.records""",
                     (feed.id, feed.source, digest, result.etag, result.last_modified,
                      snapshot_at, now, len(targets)))
    return "updated" if changed else "unchanged"


def crawl(conn: sqlite3.Connection, sources_path: Path, feeds_path: Path,
          selected: set[str], review: bool = False) -> int:
    sources = {s["id"]: s for s in tomllib.loads(sources_path.read_text())["source"]}
    feeds = [Feed(**f) for f in tomllib.loads(feeds_path.read_text())["feed"]]
    if len({f.id for f in feeds}) != len(feeds):
        raise ValueError("duplicate feed ID")
    if any(f.source not in sources for f in feeds):
        raise ValueError("unknown source in feeds")
    if selected - {f.source for f in feeds}:
        raise ValueError("selected source has no adapter")
    if review and not selected:
        raise ValueError("--review requires explicit --source")
    failures = 0
    count = 0
    for feed in feeds:
        if selected and feed.source not in selected:
            continue
        if not sources[feed.source]["enabled"] and not review:
            continue
        count += 1
        try:
            state = conn.execute("SELECT etag,last_modified FROM crawl_state WHERE feed=?",
                                 (feed.id,)).fetchone()
            result = fetch(feed.url, *(state or ("", "")))
            status = record(conn, feed, result, int(time.time()))
            print(f"{feed.id}: {status}")
        except (OSError, ValueError, sqlite3.Error) as exc:
            failures += 1
            print(f"{feed.id}: failed; last successful state retained: {exc}")
    if not count:
        print("No feeds enabled")
    return failures
