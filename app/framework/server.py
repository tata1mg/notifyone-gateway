import logging
import time

import sentry_sdk
from elasticapm import Client
from elasticapm.contrib.sanic import ElasticAPM
from sanic import Sanic, response
from sanic_openapi import openapi3_blueprint
from sentry_sdk.integrations.aiohttp import AioHttpIntegration

from app.framework.context import set_request_headers
from app.framework.errors import JSONErrorHandler
from app.framework.logs import use_json_logs

access_logger = logging.getLogger("access")


async def ping(request):
    return response.json({"ping": "pong"})


def _add_request_context(app: Sanic):
    @app.middleware("request")
    async def start_request(request):
        set_request_headers(request)
        request.ctx.started = time.monotonic()


def _add_access_log(app: Sanic):
    @app.middleware("response")
    async def log_access(request, res):
        started = getattr(request.ctx, "started", None)
        access_logger.info("", extra={
            "status_code": res.status,
            "uri": request.path,
            "http_method": request.method,
            "user_agent": request.headers.get("user-agent"),
            "response_time": int((time.monotonic() - started) * 1000) if started else None,
        })


def _setup_sentry(name: str, config: dict):
    sentry = config.get("SENTRY") or {}
    # With no DSN key, the SDK reads the SENTRY_DSN environment variable.
    if sentry:
        sentry_sdk.init(dsn=sentry.get("DSN"), integrations=[AioHttpIntegration()],
                        environment=sentry.get("ENVIRONMENT", "Local"))
        sentry_sdk.set_tag("service_name", name)


def create_app(config: dict, blueprints, listeners) -> Sanic:
    app = Sanic(config["NAME"])
    app.update_config(dict(config, REQUEST_MAX_HEADER_SIZE=16384))

    capture_exception = None
    apm = config.get("APM") or {}
    if apm.get("ENABLED"):
        client = Client(config=dict(apm, SERVICE_NAME=config["NAME"]))
        ElasticAPM(app, client=client)
        capture_exception = client.capture_exception

    _add_request_context(app)
    app.error_handler = JSONErrorHandler(capture_exception)
    for listener, event in listeners:
        app.register_listener(listener, event)
    app.blueprint(openapi3_blueprint)
    app.add_route(ping, "/ping")
    app.blueprint(blueprints)
    return app


def run(blueprints, listeners, config: dict):
    debug = config.get("DEBUG", True)
    app = create_app(config, blueprints, listeners)
    if not debug:
        # Basic config first, so the root logger has a handler to format.
        logging.basicConfig(level=logging.INFO)
        use_json_logs(config["NAME"])
        _add_access_log(app)
    _setup_sentry(config["NAME"], config)
    app.run(host=config["HOST"], port=config["PORT"], workers=config.get("WORKERS", 2),
            debug=debug, access_log=debug)
