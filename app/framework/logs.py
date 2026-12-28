"""One JSON object per log line, used when DEBUG is off."""
import json
import logging

from app.framework.context import request_id

_EXTRA_FIELDS = ("status_code", "uri", "http_method", "user_agent", "response_time")


class JSONFormatter(logging.Formatter):

    def __init__(self, service_name: str):
        super().__init__(datefmt="%Y-%m-%dT%H:%M:%S")
        self._service_name = service_name

    def format(self, record):
        message = record.getMessage()
        current_request = request_id()
        if record.name == "access":
            log_type = "access"
        else:
            log_type = "custom" if current_request else "background"
        line = {
            "timestamp": self.formatTime(record, self.datefmt),
            "loglevel": record.levelname,
            "logtype": log_type,
            "service_name": self._service_name,
            "request_id": current_request or "-",
            "message": message[:2000] + "....." if len(message) > 2000 else message,
            "traceback": self.formatException(record.exc_info) if record.exc_info else None,
        }
        line.update({field: getattr(record, field) for field in _EXTRA_FIELDS if hasattr(record, field)})
        return json.dumps(line)


def use_json_logs(service_name: str):
    """
    Each line is written once, and the root logger stays at WARNING, so only Sanic's loggers and the
    access log write at INFO. Sanic gives its loggers handlers when the app is created, so call this after that.
    """
    formatter = JSONFormatter(service_name)
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(logging.StreamHandler())
    for handler in root.handlers:
        handler.setFormatter(formatter)
    for name in ("sanic.root", "sanic.error", "sanic.access"):
        logger = logging.getLogger(name)
        # Otherwise the root handler writes the line a second time.
        logger.propagate = False
        for handler in logger.handlers:
            handler.setFormatter(formatter)
    logging.getLogger("access").setLevel(logging.INFO)
