# -*- coding: utf-8 -*-
"""
WifiCF 入口

默认启动 PyQt5 图形界面；加 --cli 进入命令行。

用法:
  python main.py
  python main.py --cli
  python main.py --cli start
  python build.py          # 打包为 dist/WifiCF.exe
"""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    if "--cli" in args:
        args.remove("--cli")
        from cli.app import main as cli_main

        return cli_main(args)

    from gui.app import main as gui_main

    return gui_main(args)


if __name__ == "__main__":
    raise SystemExit(main())
