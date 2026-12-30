import unittest
from unittest.mock import AsyncMock, patch

from app.framework.exceptions import BadRequestException
from app.models import Event
from app.services import event_notification
from app.services.event_notification import EventNotification

EVENT = Event({"id": 1, "app_name": "shop", "event_name": "order", "actions": {"slack": 1},
               "meta_info": {"priority": "high"}})


class SlackRecipientTest(unittest.IsolatedAsyncioTestCase):

    async def trigger(self, slack):
        accept = AsyncMock()
        accept.return_value.extras = {}
        with patch.object(event_notification.Notifications, "get_event", AsyncMock(return_value=EVENT)), \
                patch.object(EventNotification, "accept_notification_request", accept):
            await EventNotification.trigger_event_notification(
                {"event_id": 1, "source_identifier": "a", "to": {"slack": slack}})
        return accept.await_args.args[1]["to"]["slack"]

    async def test_the_recipient_is_passed_on(self):
        self.assertEqual(await self.trigger(["#orders"]), ["#orders"])

    async def test_only_one_name_in_a_list(self):
        for slack in ("#orders", ["#a", "#b"], [7], [""]):
            with self.assertRaises(BadRequestException):
                await self.trigger(slack)
