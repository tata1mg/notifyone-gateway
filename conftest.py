import asyncio
import os

import pytest
from sanic import Sanic
from app.framework import server
from app.framework.settings import CONFIG
from app.routes import blueprint_group
from app.listeners import listeners
from pytest_sanic.utils import TestClient

from app.constants import EventPriority
from app.service_clients import NotifyOneCoreClient
from app.services.event_notification import EventNotification

from tests.mock_resources.notifyone_core.mock_notifyone_core_apis import MockNotifyOneCoreApis


@pytest.fixture(scope="session")
def loop():
    """
    Default event loop, you should only use this event loop in your tests.
    """
    loop = asyncio.get_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def sanic_client(loop):
    """
    Create a TestClient instance for test easy use.
    test_client(app, **kwargs)
    """
    clients = []

    async def create_client(app, **kwargs):
        client = TestClient(app, **kwargs)
        await client.start_server()
        clients.append(client)
        return client

    yield create_client

    # Clean up
    if clients:
        for cli in clients:
            loop.run_until_complete(cli.close())


@pytest.fixture(scope="session")
def test_cli(loop, sanic_client):
    """Setup a test sanic app, which also serves the mocked NotifyOne Core routes"""
    Sanic.test_mode = True
    service = server.create_app(dict(CONFIG, NAME="notification_gateway_under_test"), blueprint_group, listeners)
    MockNotifyOneCoreApis.mock_apis(service)
    # The test client neither finalizes the app nor runs its listeners, so both are done here
    loop.run_until_complete(service._startup())
    client = loop.run_until_complete(sanic_client(service))
    NotifyOneCoreClient._host = "http://127.0.0.1:{}".format(client.port)
    loop.run_until_complete(service._server_event("init", "after"))
    # Update host for critical priority publisher
    EventNotification.HANDLERS[EventPriority.CRITICAL]._host = "http://localhost:{}".format(client.port)

    # Mock SQS queues
    from tests.mock_resources.aws.mock_sqs import mock_sqs_queues
    mock_sqs_queues(os.getcwd())

    return client
