class CanvasConfigError(Exception):
    """Canvas 未配置完整。"""


class CanvasError(Exception):
    """Canvas 访问失败。"""


class CanvasAuthError(CanvasError):
    """Access Token 无效或无权限，需要更新配置。"""


class CanvasUnavailableError(CanvasError):
    """Canvas 暂时不可用（超时或网络错误），可稍后重试。"""
