"""Build a public projection using an explicit redistribution allowlist."""
import os
import sqlite3
import tempfile
from pathlib import Path

import zstandard


def build(evidence: Path, output: Path, allowed: set[str]) -> None:
    if evidence.resolve() == output.resolve():
        raise ValueError("input and output must differ")
    if not evidence.is_file():
        raise FileNotFoundError(evidence)
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=output.parent, suffix=".db")
    os.close(fd)
    try:
        with sqlite3.connect(temp) as dest:
            with sqlite3.connect(evidence.resolve().as_uri() + "?mode=ro", uri=True) as src:
                src.backup(dest)
            dest.execute("PRAGMA foreign_keys=ON")
            # Approval is supplied by reviewed configuration, not by input records.
            for sid, name in dest.execute("SELECT id,name FROM sources").fetchall():
                if name not in allowed:
                    dest.execute("DELETE FROM observations WHERE source_id=?", (sid,))
                    dest.execute("DELETE FROM sources WHERE id=?", (sid,))
                else:
                    dest.execute("UPDATE sources SET redistributable=1 WHERE id=?", (sid,))
            dest.execute("DELETE FROM targets WHERE id NOT IN (SELECT target_id FROM observations)")
            dest.execute("DELETE FROM locations WHERE id NOT IN (SELECT location_id FROM observations)")
            # Runtime excludes external identifiers and original reference URLs.
            dest.execute("ALTER TABLE observations RENAME TO evidence_observations")
            dest.execute("""CREATE TABLE observations AS
                       SELECT DISTINCT e.source_id,e.target_id,e.location_id,e.evidence_kind,
                       e.status,e.scope,e.mechanism,e.protocol,e.observed_at,e.expires_at,
                       CASE WHEN m.archived=1 THEN 'archive'
                            WHEN c.feed IS NULL THEN 'unclassified'
                            WHEN e.observed_at=c.snapshot_at THEN 'latest_snapshot'
                            ELSE 'historical_snapshot' END AS snapshot_status,
                       c.feed AS feed_id,
                       CASE WHEN e.observed_at=c.snapshot_at THEN c.checked_at END AS checked_at
                       FROM evidence_observations e
                       JOIN sources s ON s.id=e.source_id
                       JOIN targets t ON t.id=e.target_id
                       LEFT JOIN crawl_state c ON c.source=s.name
                            AND c.feed=substr(e.external_id,1,instr(e.external_id,':')-1)
                            AND e.external_id=c.feed || ':' || t.kind || ':' || t.value
                       LEFT JOIN feed_metadata m ON m.feed=c.feed""")
            dest.execute("DROP TABLE IF EXISTS crawl_snapshots")
            dest.execute("DROP TABLE IF EXISTS crawl_state")
            dest.execute("DROP TABLE IF EXISTS feed_metadata")
            dest.execute("""CREATE VIEW latest_feed_observations AS SELECT * FROM observations
                       WHERE snapshot_status='latest_snapshot'""")
            dest.execute("DROP TABLE evidence_observations")
            dest.execute("CREATE INDEX runtime_lookup ON observations(target_id,location_id,observed_at)")
            dest.commit()
            dest.execute("VACUUM")
            if dest.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("runtime database integrity check failed")
        os.replace(temp, output)
    finally:
        Path(temp).unlink(missing_ok=True)


def compress(path: Path) -> Path:
    output = path.with_suffix(path.suffix + ".zst")
    with path.open("rb") as src, output.open("wb") as dst:
        zstandard.ZstdCompressor(level=10).copy_stream(src, dst)
    return output
