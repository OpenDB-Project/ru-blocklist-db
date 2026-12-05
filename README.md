# ru-blocklist-db

Open, structured and verifiable database of internet restrictions and network accessibility in Russia.

No production dataset is published yet.

## Data semantics

- Domains, domain masks, URLs, IPv4, IPv6, CIDR and IP ranges.
- A registry listing is not proof of measured blocking.
- Infrastructure and DNS associations are not confirmed IP restrictions.
- Country, region, city, provider and ASN are recorded only when known.
- A missing observation or an expired measurement does not establish accessibility.
- Historical registry snapshots must not be interpreted as current restrictions.

## Local collection and use

Python 3.12 or later is required.

```sh
python -m pip install .
ru-blocklist init --db data/evidence.db
ru-blocklist crawl --db data/evidence.db --source rublacklist --review
ru-blocklist build --db data/evidence.db --output dist/ru-blocklist.db --compress
```

All external feeds are disabled by default; `--review` explicitly permits local collection
from the selected source. Public runtime export includes only sources explicitly marked
redistributable in the reviewed source configuration. At present that allowlist is empty.

## SQLite data

| Table | Contents |
|---|---|
| targets | Normalized domains, URLs, addresses and ranges |
| locations | Geographic and network scope |
| sources | Source identifiers |
| observations | Evidence kind, status, timestamps and protocol |
| latest_feed_observations | Observations from the latest non-archival feed snapshots (not necessarily fresh) |

The `snapshot_status` field distinguishes `latest_snapshot`, `historical_snapshot`,
`archive` and `unclassified`. The latter includes observations not imported from a feed.
`checked_at` is the latest successful feed check, not an actual connectivity measurement.

For example, query registry evidence without confusing it with observed reachability:

```sql
SELECT t.kind, t.value, s.name, o.status, o.observed_at, o.snapshot_status
FROM observations o
JOIN targets t ON t.id = o.target_id
JOIN sources s ON s.id = o.source_id
WHERE t.value = 'example.com';
```

## Sources

See [source configuration](config/sources.toml) and [feed configuration](config/feeds.toml).
The pinned zapret-info archive is dated 2025-10-01. It is not a current registry feed.
CDN prefixes describe infrastructure, not censorship.

[Russian documentation](README_RU.md)
