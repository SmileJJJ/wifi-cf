# -*- coding: utf-8 -*-
"""图形界面入口。"""

from __future__ import annotations

import sys

from core import is_admin, relaunch_as_admin


def main(argv: list[str] | None = None) -> int:
    if sys.platform != "win32":
        print("本工具仅支持 Windows。")
        return 1

    # 默认提权，否则移动热点/ICS 会失败
    if not is_admin():
        print("当前不是管理员，正在请求提权...")
        relaunch_as_admin()
        return 0

    try:
        from gui.main_window import create_app
    except ImportError as exc:
        print("未安装 PyQt5，请先执行: pip install PyQt5")
        print(f"详情: {exc}")
        return 1

    app, window = create_app()
    window.show()
    return app.exec_()
