# telegram-notify

A tiny, reusable Telegram *transport*. It owns everything true of every bot —
sending a message, message-length chunking, error surfacing, credential
loading, and a test-ping CLI — and nothing domain-specific. What a message
says, when to send it, and what a send failure means stay in each consumer
project.

`requests` is its only dependency.

## Install

Pin by git tag in a consumer's `requirements.txt` (tags, never branches — a
library change must never silently break a consumer's cron):

```
telegram-notify @ git+https://github.com/wellango/telegram-notify@v0.1.0
```

The repository is public, so GitHub Actions installs it with zero extra setup.

## Usage

```python
from telegram_notify import TelegramNotifier

# Explicit construction:
TelegramNotifier(token, chat_id).send("<b>hello</b>")

# Or read credentials from the environment:
TelegramNotifier.from_env().send("<b>hello</b>")
```

### `from_env(prefix="")`

With the default empty prefix, reads `TELEGRAM_BOT_TOKEN` and
`TELEGRAM_CHAT_ID`. A prefix namespaces those names so two bots can share one
environment without fighting over variable names:

| Call | Token variable | Chat variable |
|---|---|---|
| `from_env()` | `TELEGRAM_BOT_TOKEN` | `TELEGRAM_CHAT_ID` |
| `from_env("PERSONAL")` | `PERSONAL_TELEGRAM_BOT_TOKEN` | `PERSONAL_TELEGRAM_CHAT_ID` |

It raises `RuntimeError` naming every missing variable.

### `send(text, parse_mode="HTML", disable_web_page_preview=False)`

POSTs to Telegram's `sendMessage` and returns the response. On a non-2xx
status it raises `RuntimeError` with Telegram's response body in the message —
so callers that rely on failures propagating (for example, to skip marking an
item as delivered and retry it next run) get that for free.

### `split_message(text, limit=MESSAGE_MAX_CHARS)` and `MESSAGE_MAX_CHARS`

Telegram caps a message's visible text at `MESSAGE_MAX_CHARS` (4096)
characters. `split_message` breaks long text into within-limit chunks at line
boundaries (hard-splitting a single oversized line as a last resort). It's an
optional helper — consumers that can exceed the cap call it before `send`.

## Test-ping CLI

The standard "is this new bot wired correctly?" check for every project:

```bash
TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=... python -m telegram_notify "hello"

# Namespaced bot:
PERSONAL_TELEGRAM_BOT_TOKEN=... PERSONAL_TELEGRAM_CHAT_ID=... \
  python -m telegram_notify --prefix PERSONAL "hello"
```

It reads credentials via `from_env()`, sends the message, and exits non-zero
(printing why) if the send fails.

## Design

- **Explicit constructor plus `from_env()` convenience**, rather than reading
  the environment inside `send()` — config sources vary by project.
- **Minimal API, treated as essentially finished after v0.1.** Domain
  formatting deliberately stays out: the day message-shaping logic moves in
  here, the package stops being reusable.

## Tests

No network access or token required — the send path is exercised with
`requests.post` mocked.

```bash
python -m unittest discover -s tests -v
```
