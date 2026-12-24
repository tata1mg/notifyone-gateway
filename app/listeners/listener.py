import asyncio

from app.services import EventNotification


async def setup_dispatch_notification(app, loop):
    EventNotification.setup()


other_listeners = [
    (setup_dispatch_notification, "after_server_start")
]
