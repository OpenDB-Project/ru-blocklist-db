PRAGMA user_version = 1;

CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    redistributable INTEGER NOT NULL DEFAULT 0 CHECK(redistributable IN (0,1))
);
CREATE TABLE IF NOT EXISTS targets (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL CHECK(kind IN ('domain','domain_mask','url','ip','network','range')),
    value TEXT NOT NULL,
    family INTEGER NOT NULL CHECK(family IN (0,4,6)),
    start BLOB,
    end BLOB,
    prefix INTEGER,
    UNIQUE(kind,value)
);
CREATE TABLE IF NOT EXISTS locations (
    id INTEGER PRIMARY KEY,
    country TEXT NOT NULL DEFAULT '',
    region TEXT NOT NULL DEFAULT '',
    city TEXT NOT NULL DEFAULT '',
    asn INTEGER NOT NULL DEFAULT 0 CHECK(asn BETWEEN 0 AND 4294967295),
    provider TEXT NOT NULL DEFAULT '',
    access_type TEXT NOT NULL DEFAULT '',
    UNIQUE(country,region,city,asn,provider,access_type)
);
CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES sources(id),
    target_id INTEGER NOT NULL REFERENCES targets(id),
    location_id INTEGER NOT NULL REFERENCES locations(id),
    external_id TEXT NOT NULL,
    evidence_kind TEXT NOT NULL CHECK(evidence_kind IN ('registry','measurement','community','infrastructure','dns_association')),
    status TEXT NOT NULL CHECK(status IN ('listed','delisted','accessible','blocked','suspected','unreachable','throttled','intermittent','geo_restricted','unknown','associated')),
    scope TEXT NOT NULL CHECK(scope IN ('unknown','country','region','city','network','vantage')),
    mechanism TEXT NOT NULL,
    protocol TEXT NOT NULL,
    observed_at INTEGER NOT NULL CHECK(observed_at >= 0),
    expires_at INTEGER CHECK(expires_at >= observed_at),
    reference TEXT NOT NULL,
    UNIQUE(source_id,external_id,target_id,location_id,observed_at,evidence_kind,status,mechanism,protocol,scope)
);
CREATE INDEX IF NOT EXISTS observations_lookup ON observations(target_id,location_id,observed_at);
CREATE INDEX IF NOT EXISTS observations_source ON observations(source_id,observed_at);
CREATE INDEX IF NOT EXISTS targets_ip ON targets(family,start,end);

CREATE TABLE IF NOT EXISTS crawl_state (
    feed TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    digest TEXT NOT NULL,
    etag TEXT NOT NULL,
    last_modified TEXT NOT NULL,
    snapshot_at INTEGER NOT NULL,
    checked_at INTEGER NOT NULL,
    records INTEGER NOT NULL CHECK(records > 0)
);
CREATE TABLE IF NOT EXISTS crawl_snapshots (
    id INTEGER PRIMARY KEY,
    feed TEXT NOT NULL,
    source TEXT NOT NULL,
    digest TEXT NOT NULL,
    fetched_at INTEGER NOT NULL,
    records INTEGER NOT NULL CHECK(records > 0)
);
CREATE INDEX IF NOT EXISTS crawl_snapshots_feed ON crawl_snapshots(feed, fetched_at);

CREATE TABLE IF NOT EXISTS feed_metadata (
    feed TEXT PRIMARY KEY,
    archived INTEGER NOT NULL CHECK(archived IN (0,1))
);
