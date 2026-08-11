# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
from pathlib import Path


def project_root() -> Path:
    """开发环境为仓库根目录；打包后为 PyInstaller 解压/资源目录。"""
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass)
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


PROJECT_ROOT = project_root()
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
