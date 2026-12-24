"""What callers of Gateway, and the services it calls, can see. None of this should change by accident."""
import json
import logging
import uuid
from unittest.mock import MagicMock, patch

import pytest

from app.framework import server
from app.framework.context import set_request_headers
from app.framework.errors import JSONErrorHandler
from app.framework.exceptions import AppError, BadRequestException, EmptyBodyError, UpstreamError
from app.framework.logs import JSONFormatter
from app.framework.sqs import SQSQueue
from app.service_clients.base_api_client import APIClient


def error(status, message):
    return {"is_success": False, "status_code": status,
            "error": {"message": message, "errors": [{"message": message}]}}


class TestApiContract:

    @pytest.mark.parametrize("method, path, body, status, expected", [
        ("GET", "/ping", None, 200, {"ping": "pong"}),
        ("GET", "/nope", None, 400, error(400, "Requested URL /nope not found")),
        ("GET", "/send-notification", None, 400, error(400, "Method GET not allowed for URL /send-notification")),
        ("POST", "/send-notification", "", 500, error(500, "Invalid Request")),
        ("POST", "/send-notification", "{oops", 400, error(400, "Failed when parsing body as json")),
        ("POST", "/send-notification", "[1]", 500, error(500, "Something went wrong")),
        ("POST", "/send-notification", "{}", 400, error(400, "missing required parameter - event_id")),
    ])
    async def test_responses(self, test_cli, method, path, body, status, expected):
        if method == "GET":
            response = await test_cli.get(path)
        else:
            response = await test_cli.post(path, data=body)
        assert response.status_code == status
        assert response.json() == expected

    async def test_openapi_document_is_served(self, test_cli):
        response = await test_cli.get("/swagger/swagger.json")
        assert response.status_code == 200


class FakeRequest:

    def __init__(self, headers):
        self.headers = headers


class TestHeadersPassedOn:

    async def test_headers_of_the_request_are_passed_on(self, test_cli):
        set_request_headers(FakeRequest({"X-REQUEST-ID": "rid-1", "X-VISITOR-ID": "v1", "X-SHARED-CONTEXT": "no"}))
        headers = APIClient._headers()
        assert headers["X-REQUEST-ID"] == "rid-1"
        assert headers["X-VISITOR-ID"] == "v1"
        assert headers["X-SOURCE-IP"] == ""
        assert headers["X-SERVICE-NAME"]
        assert "X-SHARED-CONTEXT" not in headers

    async def test_a_request_id_is_made_up_when_there_is_none(self, test_cli):
        set_request_headers(FakeRequest({}))
        assert uuid.UUID(APIClient._headers()["X-REQUEST-ID"])


class FailingClient:

    def __init__(self):
        self.attempts = 0

    async def send_message(self, **kwargs):
        self.attempts += 1
        raise ConnectionError("unreachable")


class TestSQSQueue:

    async def test_publishing_is_tried_three_times(self, test_cli):
        queue = SQSQueue({})
        queue._client, queue._queue_url = FailingClient(), "http://queue/q"
        assert await queue.send(json.dumps({}), {}) is False
        assert queue._client.attempts == 3

    async def test_fifo_queues_are_refused(self, test_cli):
        queue = SQSQueue({})
        queue._client, queue._queue_url = FailingClient(), "http://queue/q.fifo"
        with pytest.raises(Exception, match="message_group_id"):
            await queue.send("{}", {})


class TestJSONLogs:

    async def test_one_json_object_per_line_with_the_request_id(self, test_cli):
        set_request_headers(FakeRequest({"X-REQUEST-ID": "rid-1"}))
        record = logging.LogRecord("access", logging.INFO, __file__, 1, "x" * 2500, None, None)
        record.status_code = 200

        line = json.loads(JSONFormatter("gateway").format(record))

        assert line["request_id"] == "rid-1"
        assert line["logtype"] == "access"
        assert line["service_name"] == "gateway"
        assert line["status_code"] == 200
        assert line["message"] == "x" * 2000 + "....."


class TestErrorReporting:

    @pytest.mark.parametrize("status, reported", [(500, True), (502, True), (400, False), (404, False)])
    async def test_failures_of_other_services_are_reported(self, test_cli, status, reported):
        capture = MagicMock()
        with patch("app.framework.errors.logger") as logger:
            JSONErrorHandler(capture).default(MagicMock(), UpstreamError({"message": "x"}, status))
        assert capture.called is reported
        # Sentry picks up what is logged as an error
        assert logger.error.called is reported

    @pytest.mark.parametrize("config, dsn", [
        ({"SENTRY": {"DSN": "http://key@host/1"}}, "http://key@host/1"),
        ({"SENTRY": {"DSN": ""}}, ""),
        ({"SENTRY": {"ENVIRONMENT": "staging"}}, None),
    ])
    async def test_sentry_is_started_when_it_is_configured(self, test_cli, config, dsn):
        with patch.object(server, "sentry_sdk") as sentry_sdk:
            server._setup_sentry("gateway", config)
        assert sentry_sdk.init.call_args.kwargs["dsn"] == dsn

    async def test_sentry_is_left_alone_when_it_is_not_configured(self, test_cli):
        with patch.object(server, "sentry_sdk") as sentry_sdk:
            server._setup_sentry("gateway", {})
        assert not sentry_sdk.init.called

    def test_expected_errors_are_quiet_for_sentry(self):
        for error_class in (AppError, BadRequestException, EmptyBodyError, UpstreamError):
            assert error_class("x").quiet
