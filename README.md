# QQ-Canvas-Bot

[简体中文](README.zh-CN.md) | **English**

Browse Canvas from QQ: courses, assignments, announcements, course files, plus update pushes and deadline reminders.

Built on [NoneBot2](https://nonebot.dev/) and the official QQ Bot API. The core functionality comes from
[`nonebot-plugin-canvas-lms`](https://github.com/WorldHim/nonebot-plugin-canvas-lms).

## Features

- **Queries**: course list and detail, assignment list and detail, announcement list and detail, todo list, course file tree
- **Inline keyboards**: buttons for opening details, going back, and fetching assignment/announcement attachments
- **Update pushes**: polls Canvas on a schedule and pushes changes to courses, assignments, and announcements
- **Deadline reminders**: one reminder at 24h, 12h, and 3h before the due time, plus a late one after it passes; skipped once submitted or graded
- **Attachment delivery**: clicking an attachment button sends the file directly to the QQ direct message, falling back to a download link
- **Custom menu**: syncs the QQ direct-message menu when the bot connects, skipping the request when nothing changed to avoid platform rate limits

## Requirements

- Docker with Compose v2 (recommended), or Python 3.12+ with [uv](https://docs.astral.sh/uv/) and [nb-cli](https://nb-cli.nonebot.dev/) for local development
- A QQ bot application (AppID / AppSecret) with direct-message capability enabled
- A Canvas instance URL and a personal access token (Canvas → Account → Settings → New Access Token)

## Quick start

```sh
git clone https://github.com/theordinary0x/QQ-Canvas-Bot.git
cd QQ-Canvas-Bot

cp .env.example .env   # Windows: copy .env.example .env
# edit .env and fill in the settings below

docker compose up -d --build
docker compose logs -f
```

The Canvas access token is validated on startup. Seeing `Canvas token check passed` in the log means the configuration is correct.

### Persisting data

`docker-compose.yml` already mounts `./data`, `./config`, and `./cache` into the container, so the poll baseline and subscription survive rebuilds. Remove those volumes if you prefer ephemeral state.

### Updating

```sh
git pull
docker compose up -d --build
```

## Configuration

All settings live in `.env` at the project root. See [.env.example](.env.example).

| Variable | Required | Description |
| --- | --- | --- |
| `QQ_BOTS` | Yes | JSON array of QQ bot configs, each with `id` (AppID), `secret` (AppSecret), and `intent` |
| `CANVAS_BASE_URL` | Yes | Canvas instance URL, e.g. `https://canvas.example.edu` |
| `CANVAS_ACCESS_TOKEN` | Yes | Canvas personal access token; it grants read access to the account, so never commit it |
| `CANVAS_POLL_INTERVAL_MINUTES` | No | Poll interval in minutes, default `5`, minimum `1` |
| `CANVAS_MENU_ENABLED` | No | Whether to sync the QQ custom menu, default `true` |
| `TZ` | No | Timezone used to display times, default `Asia/Shanghai`; invalid values fall back to the system timezone |
| `COMMAND_START` | No | Command prefix, default `["/"]` |
| `LOCALSTORE_USE_CWD` | No | When `true`, data is stored inside the project directory for easier backup and volume mounting |
| `DRIVER` | No | Defaults to `~httpx+~websockets` |

The `intent` in `QQ_BOTS` needs at least:

```json
{
  "c2c_group_at_messages": true,
  "interaction": true
}
```

`interaction` receives button click callbacks; without it the inline keyboards stop responding.

## Commands

Every command starts with `/canvas`. Omitting the subcommand shows the current account.

| Command | Description |
| --- | --- |
| `/canvas user` | Current Canvas account |
| `/canvas courses` | Course list |
| `/canvas course <course_id>` | Course detail |
| `/canvas assignments <course_id> [--bucket <bucket>]` | Assignments of a course |
| `/canvas assignment <course_id> <assignment_id>` | Assignment detail |
| `/canvas announcements <course_id>` | Announcements of a course |
| `/canvas announcement <course_id> <topic_id>` | Announcement detail |
| `/canvas todo` | Todo list |
| `/canvas files <course_id>` | Course file tree |
| `/canvas subscribe` | Subscribe to update pushes |
| `/canvas unsubscribe` | Unsubscribe |
| `/canvas refresh` | Trigger a poll manually |

`--bucket` accepts `all`, `past`, `overdue`, `undated`, `ungraded`, `unsubmitted`, `upcoming`, and `future`.

## How notifications work

- APScheduler runs the poll every `CANVAS_POLL_INTERVAL_MINUTES`, with at most one instance at a time
- The first poll only establishes a baseline and pushes nothing historical
- Later polls diff courses, assignments, and announcements, then push additions and changes to the subscriber
- The subscription is global: `/canvas subscribe` records the current user, `/canvas unsubscribe` clears it
- Pushes go out over QQ direct messages (C2C) and need at least one connected QQ bot

## Data storage

Managed by `nonebot-plugin-localstore`. With `LOCALSTORE_USE_CWD=true` the files live in the project directory:

| Path | Contents |
| --- | --- |
| `data/nonebot_plugin_canvas_lms/state.json` | Poll baseline, sent-reminder records, last error |
| `config/nonebot_plugin_canvas_lms/subscription.json` | Subscriber openid |
| `cache/nonebot_plugin_canvas_lms/menu.json` | Menu fingerprint and version |

Deleting `state.json` makes the next poll rebuild the baseline; historical changes are not replayed.

## Local development

```sh
pip install uv
uv sync
pip install nb-cli

cp .env.example .env   # Windows: copy .env.example .env
nb run
```

`docker-compose.yml` reads `.env` and sets `ENVIRONMENT=prod`; the container timezone is fixed to `Asia/Shanghai`.
Running locally with `ENVIRONMENT=dev` also loads `.env.dev` (defaults to `LOG_LEVEL=DEBUG`).

Lint and type check:

```sh
uv sync --group dev
uv run ruff check .
uv run ruff format .
uv run pyright
```

Style is enforced by `ruff` (line length 88, target Python 3.12) and types are checked by `pyright` in `standard` mode.

## Project layout

```
qq_canvas_bot/plugins/   Local plugin directory (set by plugin_dirs in pyproject.toml, currently unused)
config/ data/ cache/     localstore runtime data
pyproject.toml           NoneBot plugins, adapters, and toolchain config
Dockerfile               Multi-stage build that exports dependency wheels for a slim image
```

## License

[MIT](LICENSE)
