# ru-blocklist-db

Open, structured and verifiable database of internet restrictions and network accessibility in Russia.

**Development status:** foundation / pre-release. No verified production dataset is published yet.

## Principles
- IPv4, IPv6, CIDR, IP ranges, domains, domain masks and URLs.
- Registry declarations, measured availability and infrastructure associations are separate facts.
- Geographic and network scope is explicit; unknown never implies nationwide.
- Conflicting observations are retained. A failed connection alone is not proof of censorship.
- Sources must be reviewed for redistribution rights before publication.

## Local development
Requires Python 3.12+.

```sh
python -m pip install -e '.[dev]'
python -m pytest
ru-blocklist init --db data/evidence.db
ru-blocklist ingest --db data/evidence.db --input tests/fixtures/observations.jsonl
ru-blocklist build --db data/evidence.db --output dist/ru-blocklist.db
```

The fixture contains synthetic data only. Do not distribute it as a real blocklist.

## Architecture
`crawlers` and `measurements` feed normalized observations into the evidence database. The runtime builder projects approved evidence into a compact SQLite database; timestamps and conflicting observations remain explicit. No network service is required for local development.

See [Russian documentation](README_RU.md) and [source registry](config/sources.toml).
