from canvasapi.current_user import CurrentUser

from nonebot_plugin_canvas_lms.utils.client import run_canvas_call
from nonebot_plugin_canvas_lms.utils.config import Config


async def get_current_user(config: Config) -> CurrentUser:
    """异步获取当前 Canvas 用户。

    :param config: 配置项。
    :returns: 当前用户。
    """
    return await run_canvas_call(config, lambda canvas: canvas.get_current_user())
