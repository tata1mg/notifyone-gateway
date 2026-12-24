"""Headers of the request being served that are passed on to the services it calls."""
import uuid
from contextvars import ContextVar

X_REQUEST_ID = "X-REQUEST-ID"
_PASSED_ON = ("X-VISITOR-ID", "X-SOURCE-IP", "X-SOURCE-USER-AGENT", "X-SOURCE-REFERER")

_headers: ContextVar[dict] = ContextVar("global_headers", default={})


def set_request_headers(request):
    headers = {X_REQUEST_ID: request.headers.get(X_REQUEST_ID) or str(uuid.uuid4())}
    headers.update({name: request.headers.get(name, "") for name in _PASSED_ON})
    _headers.set(headers)


def request_headers() -> dict:
    return dict(_headers.get())


def request_id():
    return _headers.get().get(X_REQUEST_ID)
