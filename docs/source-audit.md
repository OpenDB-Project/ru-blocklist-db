# Initial source audit (2026-12-05)

Collection for local review is distinct from permission to redistribute. No external source
is currently approved for publication. The adapters are tested with synthetic fixtures; live
downloads remain to be verified.

| Source | Evidence semantics | Redistribution review |
|---|---|---|
| [Antifilter.download](https://antifilter.download/) | Domain/URL candidates; IP and ipresolve are DNS-derived associations, not proof of IP blocking | Site explicitly invites reuse; retain attribution and verify upstream rights before release |
| [Antifilter.network](https://antifilter.network/ip) | IPv4 mixed registry/DNS; IPv6 mirror-derived; no independent confirmation | No explicit data license confirmed |
| [Re:filter](https://github.com/1andrevich/Re-filter-lists) | Mixed blocked/popular/georestricted domains; candidate only | Data terms not confirmed |
| [CDN ranges](https://github.com/123jjck/cdn-ip-ranges) | Infrastructure only | Upstream provider terms not confirmed |
| [Cheburcheck](https://github.com/LowderPlay/cheburcheck/blob/master/querying/dist-domains.txt) | Test target candidates only | Data terms not confirmed |
| [zapret-info](https://github.com/zapret-info/z-i) | Registry mirror; multipart CSV/archive, requires dedicated parser and freshness audit | Data terms not confirmed |

Do not import expanded /24 routing lists as exact address-level censorship evidence.
Antifilter.network and Re:filter may share upstream sources; do not count them as independent measurements.
OONI, Globalping, RIPE Atlas and remaining sources require separate audits.
