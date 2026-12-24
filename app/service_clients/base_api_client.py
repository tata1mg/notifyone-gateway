from app.framework import http
from app.framework.settings import CONFIG
from app.framework.context import request_headers
from app.framework.exceptions import UpstreamError


class APIClient:
    """
    Base class for calls to other NotifyOne services, which answer with the response envelope.
    """

    _host = ""
    _timeout = None

    @classmethod
    def _headers(cls) -> dict:
        headers = request_headers()
        headers["X-SERVICE-NAME"] = CONFIG.get("NAME", "Unknown")
        headers["X-SERVICE-VERSION"] = CONFIG.get("HTTP_VERSION", "Unknown")
        headers["Content-Type"] = "application/json"
        return headers

    @classmethod
    async def get(cls, path: str, query_params: dict = None):
        """:return: the "data" of the response"""
        _, body = await http.request(
            "GET", cls._host + path, headers=cls._headers(), query_params=query_params, timeout=cls._timeout
        )
        if not body["is_success"]:
            raise UpstreamError(body["error"], body["status_code"], body.get("meta"))
        return body["data"]
