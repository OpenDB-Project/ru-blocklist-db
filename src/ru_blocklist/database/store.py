"""Idempotent transactional ingestion; no automatic nationwide inference."""
import sqlite3

from ..models import Observation
from ..normalizers import normalize


def ingest(conn: sqlite3.Connection, obs: Observation) -> None:
    target = normalize(obs.target_kind, obs.target)
    if not obs.source.strip() or not obs.external_id.strip():
        raise ValueError("source and external_id required")
    if obs.scope in ("country", "region", "city") and not obs.country:
        raise ValueError("explicit geographic scope requires country")
    if obs.scope == "region" and not obs.region:
        raise ValueError("region required")
    if obs.scope == "city" and not obs.city:
        raise ValueError("city required")
    if obs.scope == "network" and not obs.asn and not obs.provider:
        raise ValueError("network scope requires network identity")
    if obs.evidence_kind == "measurement" and obs.scope not in ("vantage", "unknown"):
        raise ValueError("individual measurements cannot establish geographic scope")
    if obs.evidence_kind in ("infrastructure", "dns_association") and obs.status != "associated":
        raise ValueError("association is not evidence of blocking")
    if obs.evidence_kind == "registry" and obs.status not in ("listed", "delisted", "unknown"):
        raise ValueError("registry evidence is not measured availability")
    conn.execute("INSERT OR IGNORE INTO sources(name) VALUES (?)", (obs.source,))
    source_id = conn.execute("SELECT id FROM sources WHERE name=?", (obs.source,)).fetchone()[0]
    conn.execute("INSERT OR IGNORE INTO targets(kind,value,family,start,end,prefix) VALUES (?,?,?,?,?,?)",
                 (target.kind,target.value,target.family,target.start,target.end,target.prefix))
    target_id = conn.execute("SELECT id FROM targets WHERE kind=? AND value=?",
                             (target.kind,target.value)).fetchone()[0]
    location = (obs.country.upper(),obs.region,obs.city,obs.asn,obs.provider,obs.access_type)
    conn.execute("INSERT OR IGNORE INTO locations(country,region,city,asn,provider,access_type) VALUES (?,?,?,?,?,?)", location)
    location_id = conn.execute("SELECT id FROM locations WHERE country=? AND region=? AND city=? AND asn=? AND provider=? AND access_type=?", location).fetchone()[0]
    conn.execute("""INSERT INTO observations(source_id,target_id,location_id,external_id,evidence_kind,status,
                 scope,mechanism,protocol,observed_at,expires_at,reference) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                 ON CONFLICT DO NOTHING""",
                 (source_id,target_id,location_id,obs.external_id,obs.evidence_kind,obs.status,
                  obs.scope,obs.mechanism,obs.protocol,obs.observed_at,obs.expires_at,obs.reference))
