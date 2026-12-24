"""Outbound HTTP calls."""
import json

from aiohttp import ClientSession, ClientTimeout, ContentTypeError, TCPConnector
from yarl import URL

from app.framework.settings import CONFIG

DEFAULT_TIMEOUT = 60
_session = None


def _get_session() -> ClientSession:
    global _session
    if _session is None:
        _session = ClientSession(connector=TCPConnector(
            limit=CONFIG.get("CONCURRENCY_LIMIT") or 0,
            limit_per_host=CONFIG.get("CONCURRENCY_LIMIT_HOST") or 0,
        ))
    return _session


async def request(method: str, url: str, headers: dict, data=None, query_params: dict = None, timeout=None):
    """
    :return: the HTTP status and the decoded JSON body.
    Raises if the service cannot be reached in time or does not answer with JSON.
    """
    url = URL(url)
    if query_params:
        url = url.with_query(query_params)
    async with _get_session().request(
            method, url, data=json.dumps(data) if data else data, headers=headers,
            timeout=ClientTimeout(total=timeout or DEFAULT_TIMEOUT)) as res:
        try:
            body = await res.json()
        except ContentTypeError:
            body = json.loads(await res.text())
        return res.status, body
