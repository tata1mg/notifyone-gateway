"""Logging and APM setup."""
import json
import subprocess
import sys
from unittest.mock import patch

import pytest

from app.framework import server

# Runs in its own process, as logging set up here would outlive the test.
LOG_SCRIPT = """
import logging
from sanic import Sanic
from app.framework.logs import use_json_logs

Sanic("logs")
use_json_logs("gateway")
logging.getLogger("sanic.root").info("from sanic")
logging.getLogger("sanic.error").error("sanic error")
logging.getLogger().info("not written")
logging.getLogger().warning("from the app")
logging.getLogger("access").info("request")
"""


def test_each_log_line_is_written_once():
    result = subprocess.run([sys.executable, "-W", "ignore", "-c", LOG_SCRIPT],
                            capture_output=True, text=True, check=True)
    lines = [json.loads(line) for line in (result.stdout + result.stderr).splitlines()]
    assert sorted(line["message"] for line in lines) == ["from sanic", "from the app", "request", "sanic error"]


@pytest.mark.parametrize("name, config, started", [
    ("on", {"APM": {"ENABLED": True}}, True),
    ("default", {"APM": {"SERVER_URL": "http://apm"}}, True),
    ("off", {"APM": {"ENABLED": False}}, False),
    ("none", {}, False),
])
def test_apm_is_on_unless_the_config_turns_it_off(name, config, started):
    with patch.object(server, "Client"), patch.object(server, "ElasticAPM") as elastic_apm:
        server.create_app(dict(config, NAME="apm_" + name), [], [])
    assert elastic_apm.called is started
