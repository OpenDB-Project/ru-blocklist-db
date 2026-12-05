import sqlite3
from dataclasses import replace
from contextlib import closing

import pytest

from ru_blocklist.models import Observation
from ru_blocklist.normalizers import normalize
from ru_blocklist.database import connect, ingest
from ru_blocklist.builders import build


def test_normalization():
    assert normalize("domain", "ПРИМЕР.РФ.").value == "xn--e1afmkfd.xn--p1ai"
    assert normalize("ip", "2001:0db8::1").value == "2001:db8::1"
    assert normalize("network", "2001:db8::/32").prefix == 32
    assert len(normalize("range", "192.0.2.1-192.0.2.9").start) == 4
    with pytest.raises(ValueError):
        normalize("network", "192.0.2.1/24")
    assert normalize("url", "HTTPS://Example.COM:443/A?q=1#x").value == "https://example.com/A?q=1"


def test_geography_and_public_projection(tmp_path):
    evidence = tmp_path / "evidence.db"
    out = tmp_path / "runtime.db"
    a = Observation("synthetic","1","domain","example.com","measurement","suspected",1,
                    country="RU",city="Yekaterinburg",scope="vantage")
    b = replace(a, external_id="2",city="Khabarovsk",status="accessible")
    with closing(connect(evidence)) as conn, conn:
        ingest(conn,a)
        ingest(conn,a)
        ingest(conn,b)
        assert conn.execute("SELECT count(*) FROM targets").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM observations").fetchone()[0] == 2
        with pytest.raises(ValueError):
            ingest(conn,replace(a,scope="country"))
        with pytest.raises(ValueError):
            ingest(conn,replace(a,evidence_kind="infrastructure"))
    build(evidence,out,set())
    with closing(sqlite3.connect(out)) as conn:
        assert conn.execute("SELECT count(*) FROM observations").fetchone()[0] == 0
    build(evidence,out,{"synthetic"})
    with closing(sqlite3.connect(out)) as conn:
        assert conn.execute("SELECT count(*) FROM observations").fetchone()[0] == 2
        assert conn.execute("SELECT count(*) FROM locations").fetchone()[0] == 2
        assert "reference" not in {r[1] for r in conn.execute("PRAGMA table_info(observations)")}
