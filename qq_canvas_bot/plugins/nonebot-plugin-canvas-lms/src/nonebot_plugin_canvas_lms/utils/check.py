from nonebot import logger

from nonebot_plugin_canvas_lms.user import get_current_user
from nonebot_plugin_canvas_lms.utils.config import get_canvas_config
from nonebot_plugin_canvas_lms.utils.errors import (
    CanvasAuthError,
    CanvasError,
    CanvasUnavailableError,
)


async def check_canvas_token() -> None:
    """检查 Canvas Access Token 有效性。

    :raise RuntimeError: Access Token 无效。
    """
    config = get_canvas_config()
    try:
        user = await get_current_user(config)
    except CanvasUnavailableError as error:
        logger.warning(f"Skipping Canvas token validation: {error}")
        return
    except CanvasAuthError as error:
        raise RuntimeError(str(error)) from error
    except CanvasError as error:
        raise RuntimeError(f"Canvas token check failed: {error}") from error

    logger.info(f"Canvas token check passed: {user.name} (id={user.id})")
