from canvasapi.todo import Todo

from nonebot_plugin_canvas_lms.utils.client import run_canvas_call
from nonebot_plugin_canvas_lms.utils.config import Config


async def list_todo(config: Config) -> list[Todo]:
    """异步获取仪表板待办事项。

    :param config: 配置项。
    :returns: 待办列表。
    """
    return await run_canvas_call(config, lambda canvas: list(canvas.get_todo_items()))