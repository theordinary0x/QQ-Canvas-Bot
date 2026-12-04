from datetime import UTC, datetime, tzinfo


def parse_datetime(date: str | None) -> datetime | None:
    """把 ISO8601 格式时间解析为 ``datetime`` 类型。

    :param date: ISO8601 格式时间。
    :returns: 解析后的时间，失败返回 ``None``
    """
    if date is None:
        return None
    try:
        parsed = datetime.fromisoformat(date)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def format_datetime(date: datetime | None, tz: tzinfo, fmt: str) -> str:
    """把 ``datetime`` 类型时间转换为指定时区的易读时间。

    :param date: ``datetime`` 类型时间。
    :param tz: 目标时区。
    :param fmt: 目标格式。
    :returns: 按照目标时区和格式转换后的时间。
    """
    if date is None:
        return "Unknown date"
    return date.astimezone(tz).strftime(fmt)


def format_remaining_time(date: datetime | None, now: datetime | None = None) -> str:
    """把 ``datetime`` 类型时间转换为剩余时间。

    :param date: ``datetime`` 类型目标时间。
    :param now: ``datetime`` 类型当前时间。
    :returns: 剩余时间。
    """
    if date is None:
        return "No due date"
    now = now or datetime.now(UTC)
    remaining_minutes = int((date - now).total_seconds()) // 60
    if remaining_minutes <= 0:
        return "Expired"
    days, rem = divmod(remaining_minutes, 24 * 60)
    hours, minutes = divmod(rem, 60)
    if days:
        return f"{days}d {hours}h remaining"
    if hours:
        return f"{hours}h {minutes}m remaining"
    return f"{minutes}mins remaining"
