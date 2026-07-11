import unittest
from unittest import mock

from telegram_notify import MESSAGE_MAX_CHARS, TelegramNotifier, split_message


def _response(ok=True, status_code=200, text=""):
    resp = mock.Mock()
    resp.ok = ok
    resp.status_code = status_code
    resp.text = text
    return resp


class SendTests(unittest.TestCase):
    @mock.patch("telegram_notify.requests.post")
    def test_send_posts_to_sendmessage_with_expected_payload(self, post):
        post.return_value = _response()
        notifier = TelegramNotifier("tok", "123", timeout=15)

        notifier.send("hi", disable_web_page_preview=True)

        url = post.call_args.args[0]
        self.assertEqual(url, "https://api.telegram.org/bottok/sendMessage")
        self.assertEqual(
            post.call_args.kwargs["json"],
            {
                "chat_id": "123",
                "text": "hi",
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
        )
        self.assertEqual(post.call_args.kwargs["timeout"], 15)

    @mock.patch("telegram_notify.requests.post")
    def test_send_respects_parse_mode(self, post):
        post.return_value = _response()
        TelegramNotifier("tok", "123").send("hi", parse_mode="MarkdownV2")
        self.assertEqual(post.call_args.kwargs["json"]["parse_mode"], "MarkdownV2")

    @mock.patch("telegram_notify.requests.post")
    def test_send_raises_and_includes_response_body(self, post):
        post.return_value = _response(ok=False, status_code=400, text="Bad Request: chat not found")
        notifier = TelegramNotifier("tok", "123")

        with self.assertRaises(RuntimeError) as ctx:
            notifier.send("hi")

        message = str(ctx.exception)
        self.assertIn("400", message)
        self.assertIn("Bad Request: chat not found", message)

    @mock.patch("telegram_notify.requests.post")
    def test_send_returns_response_on_success(self, post):
        resp = _response()
        post.return_value = resp
        self.assertIs(TelegramNotifier("tok", "123").send("hi"), resp)


class FromEnvTests(unittest.TestCase):
    @mock.patch.dict("os.environ", {"TELEGRAM_BOT_TOKEN": "T", "TELEGRAM_CHAT_ID": "C"}, clear=True)
    def test_from_env_default_names(self):
        notifier = TelegramNotifier.from_env()
        self.assertEqual(notifier.token, "T")
        self.assertEqual(notifier.chat_id, "C")

    @mock.patch.dict(
        "os.environ",
        {"PERSONAL_TELEGRAM_BOT_TOKEN": "T2", "PERSONAL_TELEGRAM_CHAT_ID": "C2"},
        clear=True,
    )
    def test_from_env_prefixed_names(self):
        notifier = TelegramNotifier.from_env(prefix="PERSONAL")
        self.assertEqual(notifier.token, "T2")
        self.assertEqual(notifier.chat_id, "C2")

    @mock.patch.dict("os.environ", {}, clear=True)
    def test_from_env_missing_both_names_both(self):
        with self.assertRaises(RuntimeError) as ctx:
            TelegramNotifier.from_env()
        message = str(ctx.exception)
        self.assertIn("TELEGRAM_BOT_TOKEN", message)
        self.assertIn("TELEGRAM_CHAT_ID", message)

    @mock.patch.dict("os.environ", {"TELEGRAM_BOT_TOKEN": "T"}, clear=True)
    def test_from_env_names_only_the_missing_var(self):
        with self.assertRaises(RuntimeError) as ctx:
            TelegramNotifier.from_env()
        message = str(ctx.exception)
        self.assertIn("TELEGRAM_CHAT_ID", message)
        self.assertNotIn("TELEGRAM_BOT_TOKEN", message)

    @mock.patch.dict("os.environ", {"TELEGRAM_BOT_TOKEN": "", "TELEGRAM_CHAT_ID": "C"}, clear=True)
    def test_from_env_treats_empty_as_missing(self):
        with self.assertRaises(RuntimeError) as ctx:
            TelegramNotifier.from_env()
        self.assertIn("TELEGRAM_BOT_TOKEN", str(ctx.exception))

    @mock.patch.dict("os.environ", {"TELEGRAM_BOT_TOKEN": "T", "TELEGRAM_CHAT_ID": "C"}, clear=True)
    def test_from_env_prefix_missing_reports_prefixed_name(self):
        with self.assertRaises(RuntimeError) as ctx:
            TelegramNotifier.from_env(prefix="PERSONAL")
        self.assertIn("PERSONAL_TELEGRAM_BOT_TOKEN", str(ctx.exception))


class SplitMessageTests(unittest.TestCase):
    def test_short_text_returned_as_single_chunk(self):
        self.assertEqual(split_message("hello"), ["hello"])

    def test_default_limit_is_message_max_chars(self):
        self.assertEqual(split_message.__defaults__, (MESSAGE_MAX_CHARS,))

    def test_every_chunk_within_limit(self):
        text = "\n".join(f"line {i}" for i in range(100))
        chunks = split_message(text, limit=30)
        self.assertTrue(len(chunks) > 1)
        for chunk in chunks:
            self.assertLessEqual(len(chunk), 30)

    def test_split_preserves_content_when_rejoined(self):
        text = "\n".join(f"line {i}" for i in range(100))
        chunks = split_message(text, limit=30)
        self.assertEqual("\n".join(chunks), text)

    def test_splits_at_line_boundaries(self):
        text = "aaaa\nbbbb\ncccc"
        chunks = split_message(text, limit=9)
        # "aaaa\nbbbb" is 9 chars and fits; "cccc" spills to the next chunk.
        self.assertEqual(chunks, ["aaaa\nbbbb", "cccc"])

    def test_hard_splits_a_single_oversized_line(self):
        text = "x" * 25
        chunks = split_message(text, limit=10)
        self.assertEqual(chunks, ["x" * 10, "x" * 10, "x" * 5])

    def test_oversized_line_between_normal_lines(self):
        text = "short\n" + "y" * 25 + "\nend"
        chunks = split_message(text, limit=10)
        self.assertTrue(all(len(c) <= 10 for c in chunks))
        # Every character is preserved across the split (line breaks aside).
        self.assertEqual("".join(chunks).replace("\n", ""), text.replace("\n", ""))


if __name__ == "__main__":
    unittest.main()
