# qq-canvas-bot

## Get started

1 . `pip install uv #安装uv` .
`uv sync #依赖` .
`uv tool install nb-cli #用于启动机器人` .
`nb run #启动机器人` .

需要 Python 3.12+。

## 插件

`nonebot-plugin-canvas-lms` 以 git 依赖的形式安装（见 `pyproject.toml` 的
`[tool.uv.sources]`），不再放在 `qq_canvas_bot/plugins` 下。

`uv.lock` 不提交到仓库，每次 `uv sync` 都会重新解析依赖并拉取插件最新提交。
需要强制刷新时：

```bash
uv sync --refresh
```

