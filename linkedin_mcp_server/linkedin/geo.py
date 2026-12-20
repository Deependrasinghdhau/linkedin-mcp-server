"""Turn a place name into the LinkedIn geo id the redesigned job search keeps.

LinkedIn's redesigned job search (`/jobs/search-results`) drops a plain-text
`location=` parameter and falls back to the account's remembered location, but
it keeps a numeric `geoId=`. This looks the name up with LinkedIn's public
location typeahead (the one its own logged-out job search uses) and returns the
first hit's id. Any failure returns None, so the caller keeps the old
plain-text behaviour and the dropped-filter warning still tells the truth.
"""

from __future__ import annotations

import asyncio
import json
import logging
from urllib.parse import urlencode
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)

_TYPEAHEAD = "https://www.linkedin.com/jobs-guest/api/typeaheadHits"
_GEO_TYPES = "POPULATED_PLACE,ADMIN_DIVISION_2,MARKET_AREA,COUNTRY_REGION"
_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131 Safari/537.36"
)
_cache: dict[str, str | None] = {}


def _lookup(name: str) -> str | None:
    query = urlencode(
        {"typeaheadType": "GEO", "geoTypes": _GEO_TYPES, "query": name}
    )
    req = Request(f"{_TYPEAHEAD}?{query}", headers={"User-Agent": _UA})
    with urlopen(req, timeout=8) as response:
        hits = json.load(response)
    for hit in hits if isinstance(hits, list) else []:
        geo_id = str(hit.get("id", ""))
        if geo_id.isdigit():
            return geo_id
    return None


async def resolve_geo_id(location: str | None) -> str | None:
    """The geo id for `location`: itself when already numeric, else looked up."""
    if not location or not location.strip():
        return None
    name = location.strip()
    if name.isdigit():
        return name
    key = name.lower()
    if key not in _cache:
        try:
            _cache[key] = await asyncio.to_thread(_lookup, name)
        except Exception as exc:  # network, rate limit, changed response shape
            logger.debug("Geo id lookup for %r failed: %s", name, exc)
            return None
        logger.debug("Geo id for %r: %s", name, _cache[key])
    return _cache[key]
