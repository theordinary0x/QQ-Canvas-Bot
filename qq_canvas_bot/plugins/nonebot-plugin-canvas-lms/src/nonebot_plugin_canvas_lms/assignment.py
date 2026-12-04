from datetime import tzinfo

from canvasapi.assignment import Assignment

from nonebot_plugin_canvas_lms.utils.client import run_canvas_call
from nonebot_plugin_canvas_lms.utils.config import Config
from nonebot_plugin_canvas_lms.utils.time import format_datetime, parse_datetime


async def list_assignments(
    config: Config, course_id: int, bucket: str = "unsubmitted"
) -> list[Assignment]:
    """列出指定课程的作业列表。

    :param config: 配置项。
    :param course_id: 课程 ID。
    :param bucket: 筛选条件，可选 ``past, overdue, undated, ungraded, unsubmitted, upcoming, future``；默认使用 ``unsubmitted``。
    :returns: 作业列表。
    """
    return await run_canvas_call(config, lambda canvas: list(canvas.get_course(course_id).get_assignments(bucket=bucket)),)


def get_assignment_field(assignment: Assignment | dict, key: str) -> str | None:
    """获取作业信息。

    用于对 Assignment 类型与 dict 类型（Todo.assignment）的一般化处理。

    :param assignment: 作业或待办中的作业信息。
    :param key: 字段名。
    :returns: 字段值；字段不存在时返回 ``None``。
    """
    if isinstance(assignment, Assignment):
        return getattr(assignment, key)
    return assignment.get(key)


def format_assignments(
    assignments: list[Assignment] | list[dict],
    tz: tzinfo,
    fmt: str
) -> str:
    """格式化作业列表。

    :param assignments: 作业列表。
    :param tz: 用于展示截止时间的时区。
    :param fmt: 用于展示截止时间的格式。
    :returns: 格式化后的作业列表。
    """
    if not assignments:
        return "Nothing there."
    return "\n".join(
        f"- [{get_assignment_field(a, 'name') or 'Unknown'}]({get_assignment_field(a, 'html_url')}) — "
        f"due {format_datetime(parse_datetime(get_assignment_field(a, 'due_at')), tz, fmt)}"
        for a in assignments
    )
