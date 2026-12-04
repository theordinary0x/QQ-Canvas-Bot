from argparse import Namespace
from collections.abc import Awaitable, Callable

from nonebot import get_driver, logger, on_shell_command
from nonebot.exception import ParserExit
from nonebot.params import ShellCommandArgs
from nonebot.plugin import require
from nonebot.rule import ArgumentParser

require("nonebot_plugin_apscheduler")
require("nonebot_plugin_localstore")
from nonebot.adapters.qq import MessageSegment
from nonebot_plugin_apscheduler import scheduler

from nonebot_plugin_canvas_lms.announcement import format_announcements, list_announcements
from nonebot_plugin_canvas_lms.assignment import format_assignments, list_assignments
from nonebot_plugin_canvas_lms.course import format_courses, list_courses
from nonebot_plugin_canvas_lms.deadline import (
    format_deadlines,
    list_unfinished_assignments,
)
from nonebot_plugin_canvas_lms.todo import list_todo
from nonebot_plugin_canvas_lms.user import get_current_user
from nonebot_plugin_canvas_lms.utils.check import check_canvas_token
from nonebot_plugin_canvas_lms.utils.config import get_canvas_config
from nonebot_plugin_canvas_lms.utils.errors import CanvasConfigError, CanvasError
from nonebot_plugin_canvas_lms.utils.parser import add_subcommand_parser, canvas_parser

TIME_FORMAT = "%A, %B %d"

canvas_cmd = on_shell_command("canvas", parser=canvas_parser, priority=10, block=True)

CanvasHandler = Callable[[Namespace], Awaitable[None]]
ArgumentsAdder = Callable[[ArgumentParser], None]

SUBCOMMAND_HANDLERS: dict[str, CanvasHandler] = {}


def register_subcommand(
    name: str,
    help: str,
    add_arguments: ArgumentsAdder | None = None,
) -> Callable[[CanvasHandler], CanvasHandler]:
    """注册 ``/canvas <name>`` 子命令及其处理函数。

    :param name: 子命令名。
    :param help: 子命令帮助文本。
    :param add_arguments: 为子命令添加参数回调，接收子命令解析器。
    :returns: 装饰器。
    """

    def decorator(handler: CanvasHandler) -> CanvasHandler:
        parser = add_subcommand_parser(name, help)
        if add_arguments is not None:
            add_arguments(parser)
        SUBCOMMAND_HANDLERS[name] = handler
        return handler

    return decorator


@register_subcommand("user", help="show the current Canvas user name and id")
async def reply_user(args: Namespace) -> None:
    """回复当前 Canvas 用户的用户名与 id。"""
    user = await get_current_user(get_canvas_config())
    await canvas_cmd.finish(f"Canvas user: {user.name} (id={user.id})")


@register_subcommand("courses", help="list the courses of the current user")
async def reply_courses(args: Namespace) -> None:
    """回复当前 Canvas 用户的课程列表。"""
    courses = await list_courses(get_canvas_config())
    await canvas_cmd.finish(
        MessageSegment.markdown(
            "# Courses:\n"
            + format_courses(courses)
        )
    )


@register_subcommand("todo", help="show todo list")
async def reply_todo(args: Namespace) -> None:
    """回复当前 Canvas 用户的待办列表。"""
    config = get_canvas_config()
    todo = await list_todo(config)
    assignments = [
        item.assignment
        for item in todo
        if isinstance(getattr(item, "assignment", None), dict)
    ]
    await canvas_cmd.finish(
        MessageSegment.markdown(
            "# Todo:\n"
            + format_assignments(assignments, config.timezone, TIME_FORMAT)
        )
    )


@register_subcommand("announcements", help="show announcements")
async def reply_announcements(args: Namespace) -> None:
    """回复当前 Canvas 用户的待办列表；默认取过去十四天到未来十四天内。"""
    config = get_canvas_config()
    courses = await list_courses(config)
    announcements = await list_announcements(config, [c.id for c in courses])
    await canvas_cmd.finish(
        MessageSegment.markdown(
            "# Announcements:\n"
            + format_announcements(announcements)
        )
    )


def _add_assignment_arguments(parser: ArgumentParser) -> None:
    parser.add_argument("course_id", type=int, help="the id of the course")
    parser.add_argument(
        "--bucket",
        default="unsubmitted",
        choices=[
            "past",
            "overdue",
            "undated",
            "ungraded",
            "unsubmitted",
            "upcoming",
            "future",
        ],
        help="filter assignments by due date and submission status",
    )


@register_subcommand(
    "assignments",
    help="list the assignments of the selected course",
    add_arguments=_add_assignment_arguments,
)
async def reply_assignments(args: Namespace) -> None:
    """回复指定课程的作业列表。"""
    config = get_canvas_config()
    assignments = await list_assignments(config, args.course_id, args.bucket)
    await canvas_cmd.finish(
        MessageSegment.markdown(
            "# Assignments:\n"
            + format_assignments(assignments, config.timezone, TIME_FORMAT)
        )
    )


@register_subcommand(
    "deadline", help="show unfinished assignments across active courses"
)
async def reply_deadline(args: Namespace) -> None:
    """回复所有课程的未完成作业及剩余时间。"""
    config = get_canvas_config()
    assignments = await list_unfinished_assignments(config)
    await canvas_cmd.finish(
        MessageSegment.markdown(
            "# Deadlines:\n"
            + format_deadlines(assignments)
        )
    )


@canvas_cmd.handle()
async def _(args: Namespace | ParserExit = ShellCommandArgs()) -> None:
    """按子命令分发 ``/canvas <subcommand>``。"""
    if isinstance(args, ParserExit):
        await canvas_cmd.finish(args.message or "Invalid arguments")
    subcommand = args.subcommand or "user"
    handler = SUBCOMMAND_HANDLERS.get(subcommand)
    if handler is None:
        await canvas_cmd.finish(
            f"Unknown subcommand: {subcommand}\nAvailable: {', '.join(SUBCOMMAND_HANDLERS)}"
        )
    try:
        await handler(args)
    except CanvasConfigError as error:
        logger.error(f"Canvas config invalid: {error}")
        await canvas_cmd.finish(str(error))
    except CanvasError as error:
        logger.warning(f"Canvas request failed: {error}")
        await canvas_cmd.finish(str(error))


get_driver().on_startup(check_canvas_token)
