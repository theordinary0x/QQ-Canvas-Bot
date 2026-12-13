# QQ-Canvas-Bot

**简体中文** | [English](README.md)

在 QQ 里查 Canvas：课程、作业、公告、课程文件，以及新内容推送和截止提醒。

基于 [NoneBot2](https://nonebot.dev/) + QQ 官方机器人 API，核心能力由
[`nonebot-plugin-canvas-lms`](https://github.com/WorldHim/nonebot-plugin-canvas-lms) 提供。

## 功能

- **查询**：课程列表与详情、作业列表与详情、公告列表与详情、待办、课程文件树
- **交互按钮**：消息内联键盘，点按钮即可查看详情、返回上级、拉取作业/公告附件
- **更新推送**：定时轮询 Canvas，课程、作业、公告有变化时主动推送
- **截止提醒**：作业截止前 24h / 12h / 3h 各提醒一次，截止后仍可补发；已提交或已评分则跳过
- **附件投递**：点击附件按钮后直接把文件发到 QQ 单聊，失败时退回下载链接
- **自定义菜单**：Bot 连接时自动同步 QQ 单聊菜单，内容未变化则跳过，避免触发平台限流

## 前置要求

- Docker 与 Compose v2（推荐），或本地开发用的 Python 3.12+ 与 [uv](https://docs.astral.sh/uv/)、[nb-cli](https://nb-cli.nonebot.dev/)
- 一个 QQ 机器人应用（AppID / AppSecret），并已开通单聊消息能力
- Canvas 实例地址与个人 Access Token（Canvas → 账户 → 设置 → 新建访问令牌）

## 快速开始

```sh
git clone https://github.com/theordinary0x/QQ-Canvas-Bot.git
cd QQ-Canvas-Bot

cp .env.example .env   # Windows: copy .env.example .env
# 编辑 .env，填入下面的配置项

docker compose up -d --build
docker compose logs -f
```

启动时会校验 Canvas Access Token，日志出现 `Canvas token check passed` 即表示配置正确。

### 持久化数据

`docker-compose.yml` 已把 `./data`、`./config`、`./cache` 挂载进容器，重建后轮询基线与订阅都会保留。若不需要持久化，删掉这几行 volumes 即可。

### 更新

```sh
git pull
docker compose up -d --build
```

## 配置

所有配置写在项目根目录的 `.env` 中，可参考 [.env.example](.env.example)。

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `QQ_BOTS` | 是 | QQ 机器人配置的 JSON 数组，含 `id`（AppID）、`secret`（AppSecret）与 `intent` |
| `CANVAS_BASE_URL` | 是 | Canvas 实例地址，例如 `https://canvas.example.edu` |
| `CANVAS_ACCESS_TOKEN` | 是 | Canvas 个人访问令牌，等同于账号读取权限，切勿提交到仓库 |
| `CANVAS_POLL_INTERVAL_MINUTES` | 否 | 轮询间隔（分钟），默认 `5`，最小 `1` |
| `CANVAS_MENU_ENABLED` | 否 | 是否同步 QQ 自定义菜单，默认 `true` |
| `TZ` | 否 | 展示时间用的时区，默认 `Asia/Shanghai`；无效值会回退到系统时区 |
| `COMMAND_START` | 否 | 命令前缀，默认 `["/"]` |
| `LOCALSTORE_USE_CWD` | 否 | 设为 `true` 时数据存放在项目目录下，便于备份与容器挂载 |
| `DRIVER` | 否 | 默认 `~httpx+~websockets` |

`QQ_BOTS` 中的 `intent` 至少需要开启：

```json
{
  "c2c_group_at_messages": true,
  "interaction": true
}
```

`interaction` 用于接收按钮点击回调，关闭后内联键盘将无法响应。

## 命令

所有命令以 `/canvas` 开头，省略子命令时默认显示当前账号信息。

| 命令 | 说明 |
| --- | --- |
| `/canvas user` | 当前 Canvas 账号 |
| `/canvas courses` | 课程列表 |
| `/canvas course <course_id>` | 课程详情 |
| `/canvas assignments <course_id> [--bucket <bucket>]` | 课程作业列表 |
| `/canvas assignment <course_id> <assignment_id>` | 作业详情 |
| `/canvas announcements <course_id>` | 课程公告列表 |
| `/canvas announcement <course_id> <topic_id>` | 公告详情 |
| `/canvas todo` | 待办列表 |
| `/canvas files <course_id>` | 课程文件树 |
| `/canvas subscribe` | 订阅更新推送 |
| `/canvas unsubscribe` | 取消订阅 |
| `/canvas refresh` | 手动触发一次轮询 |

`--bucket` 可选值：`all`、`past`、`overdue`、`undated`、`ungraded`、`unsubmitted`、`upcoming`、`future`。

## 通知机制

- 轮询由 APScheduler 按 `CANVAS_POLL_INTERVAL_MINUTES` 执行，同一时刻只允许一个实例运行
- 首次轮询只建立基线状态，不推送历史内容
- 之后每次轮询对比课程、作业、公告的变化，把新增与修改推送给订阅者
- 订阅是全局的：`/canvas subscribe` 记录当前用户，`/canvas unsubscribe` 清除
- 推送通过 QQ 单聊（C2C）发送，需要至少一个已连接的 QQ Bot

## 数据存储

由 `nonebot-plugin-localstore` 管理，`LOCALSTORE_USE_CWD=true` 时位于项目目录：

| 路径 | 内容 |
| --- | --- |
| `data/nonebot_plugin_canvas_lms/state.json` | 轮询基线、已发送提醒记录、最近错误 |
| `config/nonebot_plugin_canvas_lms/subscription.json` | 订阅者 openid |
| `cache/nonebot_plugin_canvas_lms/menu.json` | 菜单指纹与版本号 |

删除 `state.json` 会让下一次轮询重新建立基线，不会补推历史变更。

## 本地开发

```sh
pip install uv
uv sync
pip install nb-cli

cp .env.example .env   # Windows: copy .env.example .env
nb run
```

`docker-compose.yml` 读取 `.env` 并设置 `ENVIRONMENT=prod`，容器内时区固定为 `Asia/Shanghai`。
本地以 `ENVIRONMENT=dev` 运行时还会加载 `.env.dev`（默认 `LOG_LEVEL=DEBUG`）。

代码检查：

```sh
uv sync --group dev
uv run ruff check .
uv run ruff format .
uv run pyright
```

代码风格由 `ruff` 约束（行宽 88，目标 Python 3.12），类型检查使用 `pyright` 的 `standard` 模式。

## 项目结构

```
qq_canvas_bot/plugins/   本地插件目录（由 pyproject.toml 的 plugin_dirs 指定，当前未使用）
config/ data/ cache/     localstore 运行时数据
pyproject.toml           NoneBot 插件、适配器与工具链配置
Dockerfile               多阶段构建，导出依赖 wheel 后生成精简镜像
```

## 许可证

[MIT](LICENSE)
