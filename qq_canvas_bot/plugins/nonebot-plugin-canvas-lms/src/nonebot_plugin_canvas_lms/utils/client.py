import asyncio
from collections.abc import Callable

from canvasapi import Canvas
from canvasapi.exceptions import (
    CanvasException,
    Forbidden,
    InvalidAccessToken,
    Unauthorized,
)

from nonebot_plugin_canvas_lms.utils.config import Config
from nonebot_plugin_canvas_lms.utils.errors import (
    CanvasAuthError,
    CanvasError,
    CanvasUnavailableError,
)

REQUEST_TIMEOUT = 15


def _call_canvas[T](base_url: str, token: str, call: Callable[[Canvas], T]) -> T:
    return call(Canvas(base_url, token))


async def run_canvas_call[T](
        config: Config,
        call: Callable[[Canvas], T],
        timeout: float = REQUEST_TIMEOUT
) -> T:
    """在后台线程执行 Canvas 调用，并统一转换 canvasapi 异常。

    :param config: 配置项。
    :param call: 接收 ``Canvas`` 客户端并返回结果的函数。
    :param timeout: 请求超时时限。
    :returns: ``call`` 的返回值。
    :raise CanvasAuthError: Access Token 无效或无权限。
    :raise CanvasUnavailableError: 请求超时或网络错误。
    :raise CanvasError: Canvas 返回其他错误。
    """
    base_url = str(config.canvas_base_url).rstrip("/")
    token = config.canvas_access_token.get_secret_value().strip()
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_call_canvas, base_url, token, call),
            timeout=timeout,
        )
    except TimeoutError as error:
        raise CanvasUnavailableError(
            "Canvas request timed out, please try again later"
        ) from error
    except (InvalidAccessToken, Unauthorized) as error:
        raise CanvasAuthError(
            "Canvas token is invalid or expired, please update CANVAS_ACCESS_TOKEN"
        ) from error
    except Forbidden as error:
        raise CanvasAuthError(
            "Canvas token is not allowed to access the requested resource"
        ) from error
    except CanvasException as error:
        raise CanvasError("Canvas request failed, please try again later") from error
    except OSError as error:
        raise CanvasUnavailableError(
            "Cannot reach Canvas, please try again later"
        ) from error
