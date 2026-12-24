"""The response envelope that callers of this API depend on."""
from sanic import response

# Status codes that are reported to callers as something else.
STATUS_CODE_MAPPING = {404: 400, 403: 401, 405: 400}


def send_response(data=None, status_code: int = 200):
    status_code = STATUS_CODE_MAPPING.get(status_code, status_code)
    return response.json({"data": data, "is_success": True, "status_code": status_code}, status=status_code)


def send_error(error, status_code: int, meta: dict = None):
    status_code = STATUS_CODE_MAPPING.get(status_code, status_code)
    if not isinstance(error, dict):
        error = {"message": error, "errors": [{"message": error}]}
    body = {"is_success": False, "status_code": status_code, "error": error}
    if meta:
        body["meta"] = meta
    return response.json(body, status=status_code)
