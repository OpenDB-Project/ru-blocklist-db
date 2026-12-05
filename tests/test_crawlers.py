import gzip
import sqlite3
from contextlib import closing

import pytest

from ru_blocklist.builders import build
from ru_blocklist.crawlers.http import Download
from ru_blocklist.crawlers.plain import Feed, parse
from ru_blocklist.crawlers.runner import record
from ru_blocklist.database import connect


def test_plain_parser():
    assert len(parse(b"Example.COM\nexample.com.\n# comment\n", "domain")) == 1
    assert parse(b"2001:db8::/32\n", "ipv6")[0].family == 6
    with pytest.raises(ValueError):
        parse(b"192.0.2.0/24\n", "ipv6")
    with pytest.raises(ValueError):
        parse(b"<html>error</html>", "domain")
    with pytest.raises(ValueError):
        parse(b"", "domain")


def test_snapshot_history(tmp_path):
    feed = Feed("f", "source", "https://example.com/feed", "domain", "community", "suspected")
    with closing(connect(tmp_path / "e.db")) as conn:
        assert record(conn, feed, Download(b"a.example\nb.example", "one"), 10) == "updated"
        assert record(conn, feed, Download(b"B.EXAMPLE\na.example", "two"), 20) == "unchanged"
        assert record(conn, feed, Download(None), 25) == "unchanged"
        with pytest.raises(ValueError):
            record(conn, feed, Download(b""), 30)
        assert conn.execute("SELECT checked_at,records FROM crawl_state").fetchone() == (25, 2)
        assert record(conn, feed, Download(b"a.example", "three"), 40) == "updated"
        assert conn.execute("SELECT count(*) FROM crawl_snapshots").fetchone()[0] == 2
        assert conn.execute("SELECT count(*) FROM observations").fetchone()[0] == 3
        assert conn.execute("SELECT snapshot_at,records FROM crawl_state").fetchone() == (40, 1)


def test_registry_formats():
    assert parse(b'["Example.COM", "*.example.org"]', "json_domain")[1].kind == "domain_mask"
    assert len(parse(b'["192.0.2.0/24", "2001:db8::1"]', "json_ip")) == 2
    data = "192.0.2.1|2001:db8::1;example.org;https://example.org/a;ФНС;123;2020-01-01"
    targets = parse(gzip.compress(data.encode("cp1251")), "registry_gzip")
    assert {t.kind for t in targets} == {"ip", "domain", "url"}
    assert len(targets) == 4
    with pytest.raises(ValueError):
        parse(b'{"error":"unavailable"}', "json_ip")


def test_runtime_snapshot_classification(tmp_path):
    evidence = tmp_path / "e.db"
    runtime = tmp_path / "r.db"
    current = Feed("f", "source", "https://example.com/feed", "domain", "community", "suspected")
    archive = Feed("a", "source", "https://example.com/archive", "domain", "registry", "listed", 1)
    with closing(connect(evidence)) as conn:
        record(conn, current, Download(b"a.example\nb.example"), 10)
        record(conn, current, Download(b"a.example"), 20)
        record(conn, archive, Download(b"old.example"), 30)
    build(evidence, runtime, {"source"})
    with closing(sqlite3.connect(runtime)) as conn:
        assert conn.execute("SELECT count(*) FROM latest_feed_observations").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM observations WHERE snapshot_status='historical_snapshot'").fetchone()[0] == 2
        assert conn.execute("SELECT observed_at FROM observations WHERE snapshot_status='archive'").fetchone()[0] == 1
        assert conn.execute("SELECT checked_at FROM latest_feed_observations").fetchone()[0] == 20
