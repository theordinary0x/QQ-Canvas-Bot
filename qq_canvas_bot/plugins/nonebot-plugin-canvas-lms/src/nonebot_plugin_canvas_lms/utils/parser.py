from nonebot.rule import ArgumentParser

canvas_parser = ArgumentParser("canvas")
canvas_parser.set_defaults(subcommand="user")
canvas_subparsers = canvas_parser.add_subparsers(dest="subcommand")


def add_subcommand_parser(name: str, help: str) -> ArgumentParser:
    """注册 ``/canvas <name>`` 子命令。

    :param name: 子命令名。
    :param help: 子命令帮助文本。
    :returns: 该子命令的解析器，可继续添加参数。
    """
    return canvas_subparsers.add_parser(name, help=help)
