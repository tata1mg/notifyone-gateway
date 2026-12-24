"""Errors that are turned into the error response. See app/framework/errors.py."""


class AppError(Exception):
    status_code = 500
    # Sentry's Sanic integration skips quiet errors. Without this, every rejected request is sent to Sentry.
    quiet = True

    def __init__(self, error, status_code: int = None, meta: dict = None):
        super().__init__(error)
        self.error = error
        self.status_code = status_code or self.status_code
        self.meta = meta


class BadRequestException(AppError):
    status_code = 400


class EmptyBodyError(AppError):
    # Answered with a 500, as it always has been.
    status_code = 500


class UpstreamError(AppError):
    """Another service answered with is_success false; its error is passed on to the caller."""
