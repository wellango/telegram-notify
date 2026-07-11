"""telegram-notify: a tiny, reusable Telegram *transport*.

This package owns everything true of every bot — sending a message,
message-length chunking, error surfacing, and credential loading — and
nothing domain-specific. What a message says, when to send it, and what a
send failure means belong to each consumer project, not here.

Typical use::

    from telegram_notify import TelegramNotifier

    TelegramNotifier.from_env().send("<b>hello</b>")

See the README for the design rationale.
"""
import os

import requests

__version__ = "0.1.0"

__all__ = ["TelegramNotifier", "MESSAGE_MAX_CHARS", "split_message"]

# Telegram caps a message's visible text at 4096 characters. The API rejects
# a longer send, so consumers that can exceed it should split_message() first.
MESSAGE_MAX_CHARS = 4096


class TelegramNotifier:
    """Send messages to a Telegram chat through a bot token.

    The constructor is explicit — config sources vary by project, so reading
    the environment is opt-in via :meth:`from_env` rather than baked into
    ``send``.
    """

    def __init__(self, token, chat_id, timeout=30):
        self.token = token
        self.chat_id = chat_id
        self.timeout = timeout

    @classmethod
    def from_env(cls, prefix=""):
        """Build a notifier from environment variables.

        With the default empty prefix, reads ``TELEGRAM_BOT_TOKEN`` and
        ``TELEGRAM_CHAT_ID``. A ``prefix`` namespaces those names so two bots
        can share one environment without fighting over variable names::

            from_env()             -> TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID
            from_env("PERSONAL")   -> PERSONAL_TELEGRAM_BOT_TOKEN /
                                      PERSONAL_TELEGRAM_CHAT_ID

        Raises :class:`RuntimeError` naming every missing variable.
        """
        p = f"{prefix}_" if prefix else ""
        token_var = f"{p}TELEGRAM_BOT_TOKEN"
        chat_var = f"{p}TELEGRAM_CHAT_ID"
        token = os.environ.get(token_var)
        chat_id = os.environ.get(chat_var)
        missing = [
            name
            for name, value in ((token_var, token), (chat_var, chat_id))
            if not value
        ]
        if missing:
            raise RuntimeError(
                "Missing required environment variable(s): " + ", ".join(missing)
            )
        return cls(token, chat_id)

    def send(self, text, parse_mode="HTML", disable_web_page_preview=False):
        """POST ``text`` to Telegram's ``sendMessage`` and return the response.

        On a non-2xx status, raises :class:`RuntimeError` with Telegram's
        response body in the message — the detail a caller needs to see why a
        send was rejected. Callers relying on failures to propagate (e.g. to
        skip marking an item as delivered) get that for free.
        """
        resp = requests.post(
            f"https://api.telegram.org/bot{self.token}/sendMessage",
            json={
                "chat_id": self.chat_id,
                "text": text,
                "parse_mode": parse_mode,
                "disable_web_page_preview": disable_web_page_preview,
            },
            timeout=self.timeout,
        )
        if not resp.ok:
            raise RuntimeError(
                f"Telegram send failed ({resp.status_code}): {resp.text}"
            )
        return resp


def split_message(text, limit=MESSAGE_MAX_CHARS):
    """Split ``text`` into chunks no longer than ``limit`` characters.

    Breaks at line boundaries so formatting stays intact; a single line
    longer than ``limit`` is hard-split as a last resort. Returns a list with
    at least one element (the original text when it already fits).
    """
    if len(text) <= limit:
        return [text]

    chunks = []
    current = ""
    for line in text.split("\n"):
        # A single line that can't fit any chunk must be hard-split.
        while len(line) > limit:
            if current:
                chunks.append(current)
                current = ""
            chunks.append(line[:limit])
            line = line[limit:]
        candidate = line if not current else current + "\n" + line
        if len(candidate) > limit:
            chunks.append(current)
            current = line
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks
