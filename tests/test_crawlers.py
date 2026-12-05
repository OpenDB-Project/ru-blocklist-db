from contextlib import closing

import pytest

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
