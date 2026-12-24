"""Publishing to one SQS queue."""
import logging

from aiobotocore.config import AioConfig
from aiobotocore.session import get_session

logger = logging.getLogger()

TIMEOUT_SECONDS = 10
ATTEMPTS = 3


class SQSQueue:

    def __init__(self, config: dict):
        self._config = config
        self._client = None
        self._queue_url = None

    async def connect(self, queue_name: str):
        config = self._config
        options = {"connect_timeout": config.get("connect_timeout") or TIMEOUT_SECONDS,
                   "read_timeout": config.get("read_timeout") or TIMEOUT_SECONDS,
                   "signature_version": config.get("signature_version") or None}
        if config.get("SQS_MAX_CONNECTIONS"):
            options["max_pool_connections"] = config["SQS_MAX_CONNECTIONS"]
        self._client = await get_session().create_client(
            "sqs",
            region_name=config.get("SQS_REGION", "ap-south-1"),
            endpoint_url=config.get("SQS_ENDPOINT_URL") or None,
            aws_access_key_id=config.get("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=config.get("AWS_SECRET_ACCESS_KEY"),
            config=AioConfig(**options),
        ).__aenter__()
        self._queue_url = (await self._client.get_queue_url(QueueName=queue_name))["QueueUrl"]

    async def send(self, body: str, attributes: dict) -> bool:
        """:return: False if every attempt failed."""
        if ".fifo" in self._queue_url:
            raise Exception("message_group_id is required to publish to a FIFO queue")
        for attempt in range(ATTEMPTS):
            try:
                await self._client.send_message(
                    QueueUrl=self._queue_url, MessageBody=body, MessageAttributes=attributes)
                return True
            except Exception as error:
                if "RequestTooLong" in str(error):
                    raise
                logger.info("Publishing to SQS failed, attempt %s: %s", attempt + 1, error)
        return False

    async def close(self):
        if self._client:
            await self._client.close()
