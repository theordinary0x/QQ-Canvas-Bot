from canvasapi.course import Course

from nonebot_plugin_canvas_lms.utils.client import run_canvas_call
from nonebot_plugin_canvas_lms.utils.config import Config


async def list_courses(config: Config) -> list[Course]:
    """异步获取当前用户课程列表。

    :param config: 配置项。
    :returns: 课程列表。
    """
    return await run_canvas_call(config, lambda canvas: list(canvas.get_courses(include=["html_url"])))


def format_courses(courses: list[Course]) -> str:
    """格式化课程列表。

    :param assignment: 课程列表。
    :returns: 格式化后的课程列表。
    """
    if not courses:
        return "Nothing there."
    return "\n".join(f"- [{c.name}]({c.html_url}) ({c.id})" for c in courses)
