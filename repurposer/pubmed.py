"""PubMed paper counts for a drug + disease pair (NCBI E-utilities)."""
import threading
import time
from urllib.parse import quote_plus

import httpx

from . import config

_lock = threading.Lock()
_last_call = 0.0


def search_url(drug: str, disease: str) -> str:
    return "https://pubmed.ncbi.nlm.nih.gov/?term=" + quote_plus(f'"{drug}" AND "{disease}"')


def count_papers(drug: str, disease: str, client: httpx.Client | None = None) -> int | None:
    """Number of PubMed records mentioning both terms, or None if unavailable."""
    global _last_call
    params = {
        "db": "pubmed",
        "term": f'"{drug}"[Title/Abstract] AND "{disease}"[Title/Abstract]',
        "retmode": "json",
        "retmax": 0,
    }
    if config.NCBI_API_KEY:
        params["api_key"] = config.NCBI_API_KEY
    if config.NCBI_EMAIL:
        params["email"] = config.NCBI_EMAIL
    interval = 0.12 if config.NCBI_API_KEY else 0.36  # NCBI limit: 10/s with key, 3/s without
    with _lock:
        wait = interval - (time.monotonic() - _last_call)
        if wait > 0:
            time.sleep(wait)
        _last_call = time.monotonic()
    own = client is None
    client = client or httpx.Client(timeout=config.HTTP_TIMEOUT)
    try:
        r = client.get(f"{config.NCBI_EUTILS_URL}/esearch.fcgi", params=params)
        r.raise_for_status()
        return int(r.json()["esearchresult"]["count"])
    except (httpx.HTTPError, KeyError, ValueError):
        return None
    finally:
        if own:
            client.close()
