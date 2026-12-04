# 开启延迟解析类型注解：让 Python 把 `: datetime | None` 这类类型提示先存成文本，
# 兼容老版本检查规则（如 pyproject.toml 里设置的 py39），同时能避免循环导入问题
from __future__ import annotations

# asyncio：Python 自带的异步编程工具库，这里主要用它的 gather 来“同时并发发请求”
import asyncio

# dataclass：Python 装饰器，帮我们自动给“装数据的类”生成 __init__ 构造函数等样板代码
from dataclasses import dataclass

# logger是一个nonebot自带的日子打印工具
from nonebot import logger

# datetime：处理具体日期时间；timezone：表示时区（比如全球统一的 UTC 时区）
from datetime import datetime, timezone

# TYPE_CHECKING：一个特殊布尔常量。平时程序真跑起来时它是 False；
# 只有 VS Code / Pyright 做静态类型检查时它才为 True
from typing import TYPE_CHECKING

# 复用队友写好的方法：list_assignments 用于拉取某门课的作业列表
from nonebot_plugin_canvas_lms.assignment import list_assignments

# 复用队友写好的方法：list_courses 用于拉取当前用户的课程列表
from nonebot_plugin_canvas_lms.course import list_courses

# 导入自定义异常类：CanvasAuthError（无权限/Token错）、CanvasError（其他Canvas报错）
from nonebot_plugin_canvas_lms.utils.errors import (
    CanvasAuthError,
    CanvasError,
    CanvasUnavailableError,
)

# 复用队友写好的时间工具：
# format_remaining_time 把截止时间转成“还剩 X 天 X 小时”；parse_datetime 解析时间字符串
from nonebot_plugin_canvas_lms.utils.time import format_remaining_time, parse_datetime

# 只有做类型检查时才导入 Course 和 Config，避免运行时多加载不必要的模块或循环导入
if TYPE_CHECKING:
    from canvasapi.course import Course

    from nonebot_plugin_canvas_lms.utils.config import Config


# @dataclass 会自动帮这个类生成 __init__(course_name, name, due_at, html_url)
# slots=True 是性能优化参数：固定好这 4 个字段，更省内存、读写属性也更快
@dataclass(slots=True)
class UnfinishedAssignment:
    """整理后的未完成作业信息。"""

    # 这份作业属于哪门课的名字（字符串）
    course_name: str
    # 作业标题（字符串）
    name: str
    # 截止时间：可能是一个 datetime 对象，也可能没有设截止日期（所以可以是 None）
    due_at: datetime | None
    # 作业在 Canvas 网页上的跳转链接（字符串）
    html_url: str


# async def 定义一个异步函数（协程）：里面遇到 await 等待网络时不会卡死整个机器人
async def list_unfinished_assignments(
    # 参数 1：插件配置对象（包含学校网址和 Token）
    config: Config,
    # 单独一个星号 * 表示：它后面的参数必须用“关键字传参”（如 include_overdue=True），
    # 不能省略参数名直接按位置传
    *,
    # 参数 2：是否包含已经过期（逾期）的作业，默认 False 表示不显示已过期的
    include_overdue: bool = True,
    # 返回值类型注解：返回一个装满 UnfinishedAssignment 对象的列表
) -> list[UnfinishedAssignment]:
    """并发拉取所有在修课程的未提交作业，并按截止时间从近到远排序。

    :param config: 配置项。
    :param include_overdue: 是否包含已逾期的未提交作业。
    :returns: 整理后的未完成作业列表。
    """
    # 1. 先异步获取当前用户的所有课程；await 表示等待网络请求返回结果
    courses = await list_courses(config)

    # 2. 用“列表推导式”过滤掉不能正常访问的课程，只留下有效课程：
    valid_courses = [
        # 把符合下面 if 条件的 course 放进新列表 valid_courses
        course
        # 遍历刚刚拿到的每一门课
        for course in courses
        # 并且 access_restricted_by_date 不能为 True（有些往年/未开放课程被日期锁住了）
        if not getattr(
            course, "access_restricted_by_date", False
        )  # 如果有access...字段
        # 那么就获取,如果没有就返回false
    ]

    # 获取当前这一刻的 UTC 标准时间（带时区），用来和作业的截止时间比较是否已经过期
    now = datetime.now(timezone.utc)

    # 定义一个内部异步小函数：专门负责拉取“单门课程”的未提交作业
    async def _fetch_course(course: Course) -> list[UnfinishedAssignment]:
        # try...except 用于捕获错误，防止其中一门课出错导致整个查询崩溃
        try:
            # 异步拉取当前这门课（course.id）下所有未提交（bucket="unsubmitted"）的作业
            assignments = await list_assignments(
                config, course.id, bucket="unsubmitted"
            )
        # 如果这门课没有权限访问（CanvasAuthError）或请求出错（CanvasError）
        except CanvasUnavailableError:
            raise
        except (CanvasAuthError, CanvasError) as error:
            # 直接跳过这门课，返回一个空列表，不影响其他课程的结果
            logger.warning(f"跳过{course.name}({course.id}):{error}")
            return []

        # 准备一个空列表，用来装这门课整理好的作业对象
        items: list[UnfinishedAssignment] = []
        # 遍历从 Canvas 拉回来的每一份原始作业
        for assignment in assignments:
            # 取出原始截止时间字符串并解析成带时区的 datetime（没设 DDL 则为 None）
            due_at = parse_datetime(getattr(assignment, "due_at", None))
            # 如果不显示过期作业，且这份作业有截止时间，且截止时间早于现在（已过期）
            if not include_overdue and due_at is not None and due_at < now:
                # continue 跳过本次循环，不把这条过期作业加进结果里
                continue
            # 把需要展示的信息打包成 UnfinishedAssignment 对象，追加到 items 列表末尾
            items.append(
                UnfinishedAssignment(
                    # 记录这门课的名字（原始 assignment 对象自己不带课程名）
                    course_name=course.name,
                    # 记录作业名称
                    name=assignment.name,
                    # 记录解析好的截止时间
                    due_at=due_at,
                    # 安全取网页链接；如果取出来是 None 或空，就用 or "" 兜底成空字符串
                    html_url=getattr(assignment, "html_url", "") or "",
                )
            )
        # 返回这门课整理好的全部未完成作业
        return items

    # 3. 并发请求所有课程：
    # (_fetch_course(course) for course in valid_courses) 为每门课建一个异步任务；
    # 前面的 * 号把任务解包传给 asyncio.gather，让所有课程“同时请求”而不排队；
    # grouped 的结构是“列表套列表”，比如 [[课1作业], [课2作业], ...]
    grouped = await asyncio.gather(*(_fetch_course(course) for course in valid_courses))

    # 4. 用双层列表推导式把“列表套列表”拍平成一个一维列表：[作业1, 作业2, ...]
    all_items = [item for group in grouped for item in group]

    # 5. 原地对 all_items 排序，按截止时间从近到远排列
    all_items.sort(
        # key 指定每条作业用什么规则比大小；返回一个二元元组 (是否无DDL, 时间)：
        key=lambda item: (
            # 第 1 项：due_at is None 是布尔值（False=0 在前，True=1 在后），
            # 这样可以确保“有截止时间的作业”永远排在“没设截止时间的作业”前面
            item.due_at is None,
            # 第 2 项：有截止时间按时间先后排；若为 None 则给个最大时间兜底，
            # 避免 None 和 datetime 之间无法比较大小的 TypeError 报错
            item.due_at or datetime.max.replace(tzinfo=timezone.utc),
        )
    )
    # 返回最终排好序的未完成作业列表
    return all_items


# 普通同步函数（def）：只做纯内存字符串拼接，不需要联网等待，所以不用写 async
def format_deadlines(assignments: list[UnfinishedAssignment]) -> str:
    """将未完成作业列表格式化为 Markdown 文本。

    :param assignments: 未完成作业列表。
    :returns: 格式化后的 Markdown 字符串。
    """
    # 如果列表是空的（not [] 为 True），说明没有符合条件的未完成作业
    if not assignments:
        # 直接返回和队友其他命令风格一致的提示文本
        return "Nothing there."
    # 准备一个字符串列表，每一项存一行 Markdown 文本
    lines: list[str] = []
    # 逐条遍历整理好的未完成作业
    for item in assignments:
        # 三元表达式：有网页链接就拼成 Markdown [作业名](链接)，否则只显示作业名
        title = f"[{item.name}]({item.html_url})" if item.html_url else item.name
        # 调用队友写的工具函数，算出类似 "16h 41m remaining" 的剩余时间文字
        remaining = format_remaining_time(item.due_at)
        # 拼成 "- **[课程名]** [作业名](链接) — 剩余时间" 放进 lines 列表
        lines.append(
            f"课程: **[{item.course_name}]** 作业:{title} 剩余时间:{remaining}"
        )
    # 用换行符 "\n" 把列表里的所有行粘成一整段多行字符串并返回
    return "\n".join(lines)
