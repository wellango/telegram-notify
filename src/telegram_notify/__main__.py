"""Test-ping CLI — the standard "is this bot wired correctly?" check.

    python -m telegram_notify "hello"
    python -m telegram_notify --prefix PERSONAL "hello"

Credentials come from the environment via ``TelegramNotifier.from_env``.
Exits non-zero (and prints why) if the send fails.
"""
import argparse
import sys

from . import TelegramNotifier


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m telegram_notify",
        description="Send a test message to a Telegram chat.",
    )
    parser.add_argument("text", help="message text to send")
    parser.add_argument(
        "--prefix",
        default="",
        help="env-var prefix, e.g. PERSONAL for PERSONAL_TELEGRAM_BOT_TOKEN",
    )
    parser.add_argument(
        "--parse-mode",
        default="HTML",
        help="Telegram parse mode (default: HTML)",
    )
    args = parser.parse_args(argv)

    try:
        notifier = TelegramNotifier.from_env(prefix=args.prefix)
        notifier.send(args.text, parse_mode=args.parse_mode)
    except Exception as exc:
        print(f"Failed to send: {exc}", file=sys.stderr)
        return 1
    print("Sent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
