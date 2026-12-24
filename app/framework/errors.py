import logging

from sanic.exceptions import SanicException
from sanic.handlers import ErrorHandler

from app.framework.exceptions import AppError, UpstreamError
from app.framework.responses import send_error

logger = logging.getLogger()

# Answers from another service that are the caller's doing. Any other is reported as a failure.
UPSTREAM_CLIENT_ERRORS = {400, 401, 403, 404}


class JSONErrorHandler(ErrorHandler):
    """Answers every error with the error envelope."""

    def __init__(self, capture_exception=None):
        super().__init__()
        self._capture_exception = capture_exception or (lambda: None)

    def default(self, request, exception):
        name = exception.__class__.__name__
        if isinstance(exception, SanicException):
            logger.error("Handled exception %s for %s", name, request.path)
            self._capture_exception()
            return send_error(exception.args[0], exception.status_code)
        if isinstance(exception, UpstreamError) and exception.status_code not in UPSTREAM_CLIENT_ERRORS:
            logger.error("Inter service exception %s for %s", name, request.path)
            self._capture_exception()
            return send_error(exception.error, exception.status_code, exception.meta)
        if isinstance(exception, AppError):
            logger.info("Handled exception %s for %s", name, request.path)
            return send_error(exception.error, exception.status_code, exception.meta)
        logger.error("Unhandled exception %s for %s", name, request.path, exc_info=exception)
        self._capture_exception()
        return send_error("Something went wrong", 500)
