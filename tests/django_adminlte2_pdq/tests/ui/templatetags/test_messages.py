"""
Tests for the message templates (adminlte2/partials/_messages.html), and grouping messages by level.
"""

# Third-Party Imports.
from django.contrib.messages import constants
from django.contrib.messages.storage.base import Message
from django.template.loader import render_to_string
from django.test import SimpleTestCase, override_settings

# Internal Imports.
from adminlte2_pdq.templatetags.adminlte_tags import get_message_items


# Module Variables.
CLOSE_BUTTON = '<button type="button" class="close" data-dismiss="alert" aria-hidden="true">&times;</button>'
ALERT_CLASSES = {
    constants.DEBUG: "alert-info",
    constants.INFO: "alert-primary",
    constants.SUCCESS: "alert-success",
    constants.WARNING: "alert-warning",
    constants.ERROR: "alert-error",
}


def alert(level, *texts):
    """The HTML of one alert: the text of a single message, or several messages with a line between them."""
    if len(texts) == 1:
        body = texts[0]
    else:
        body = '<hr class="pdq-message-separator">'.join(f'<div class="pdq-message">{text}</div>' for text in texts)
    alert_class = ALERT_CLASSES.get(level, "alert-default")
    return f'<div class="alert {alert_class} alert-dismissible">{CLOSE_BUTTON}{body}</div>'


class MessagesTestCase(SimpleTestCase):
    """The alerts _messages.html renders for the page's messages."""

    MESSAGES = [
        Message(constants.INFO, "Info one"),
        Message(constants.ERROR, "Error one"),
        Message(constants.INFO, "Info two"),
        Message(constants.SUCCESS, "Success one"),
        Message(constants.DEBUG, "Debug one"),
        Message(35, "Custom level"),
        Message(constants.ERROR, "Error two"),
    ]

    def render(self, messages):
        """Render the messages partial for these messages."""
        return render_to_string(
            "adminlte2/partials/_messages.html",
            {"messages": messages, "DEFAULT_MESSAGE_LEVELS": constants.DEFAULT_LEVELS},
        )

    def test__one_alert_per_message(self):
        """By default, each message is its own alert, in the order the messages were added, as before grouping."""
        self.assertHTMLEqual(
            "".join(alert(message.level, message.message) for message in self.MESSAGES), self.render(self.MESSAGES)
        )

    @override_settings(ADMINLTE2_GROUP_MESSAGES=True)
    def test__grouped(self):
        """With ADMINLTE2_GROUP_MESSAGES, each level's messages are one alert, most severe level first. A level with
        one message looks the same as without grouping."""
        self.assertHTMLEqual(
            alert(constants.ERROR, "Error one", "Error two")
            + alert(35, "Custom level")
            + alert(constants.SUCCESS, "Success one")
            + alert(constants.INFO, "Info one", "Info two")
            + alert(constants.DEBUG, "Debug one"),
            self.render(self.MESSAGES),
        )

    @override_settings(ADMINLTE2_GROUP_MESSAGES=True)
    def test__grouped__single_messages(self):
        """With one message of each level, grouping changes only the order."""
        messages = [Message(constants.INFO, "Info"), Message(constants.WARNING, "Warning")]

        self.assertHTMLEqual(alert(constants.WARNING, "Warning") + alert(constants.INFO, "Info"), self.render(messages))

    def test__no_messages(self):
        """Without messages, nothing is rendered, grouped or not."""
        for group in (False, True):
            with self.subTest(group=group), override_settings(ADMINLTE2_GROUP_MESSAGES=group):
                self.assertEqual("", self.render([]).strip())
                self.assertEqual([], get_message_items(None))
