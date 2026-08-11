# -*- coding: utf-8 -*-
"""
使用 PyInstaller 打包 WifiCF 为单文件可执行程序。

用法（在项目根目录）:
  python build.py
  python build.py --clean-only

产物:
  dist/WifiCF.exe
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"
SPEC = ROOT / "WifiCF.spec"


def clean() -> None:
    for path in (DIST, BUILD):
        if path.exists():
            shutil.rmtree(path, ignore_errors=True)
            print(f"已清理: {path}")
    for leftover in ROOT.glob("*.pyc"):
        leftover.unlink(missing_ok=True)


def ensure_pyinstaller() -> None:
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("未安装 PyInstaller，正在安装...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "pyinstaller>=6.0"]
        )


def ensure_deps() -> None:
    try:
        import PyQt5  # noqa: F401
    except ImportError:
        print("未安装 PyQt5，正在安装依赖...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")]
        )


def build() -> int:
    if not SPEC.exists():
        print(f"缺少 spec 文件: {SPEC}")
        return 1

    scripts = ROOT / "scripts"
    if not scripts.is_dir() or not any(scripts.glob("*.ps1")):
        print(f"缺少 PowerShell 脚本目录: {scripts}")
        return 1

    ensure_deps()
    ensure_pyinstaller()
    clean()

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        str(SPEC),
    ]
    print("执行:", " ".join(cmd))
    result = subprocess.run(cmd, cwd=str(ROOT))
    if result.returncode != 0:
        print("打包失败。")
        return result.returncode

    exe = DIST / "WifiCF.exe"
    if not exe.exists():
        print("打包结束但未找到 dist/WifiCF.exe")
        return 1

    size_mb = exe.stat().st_size / (1024 * 1024)
    print()
    print("=" * 50)
    print(f"打包成功: {exe}")
    print(f"文件大小: {size_mb:.1f} MB")
    print("说明: 已启用管理员权限清单，双击会触发 UAC。")
    print("=" * 50)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="打包 WifiCF")
    parser.add_argument(
        "--clean-only",
        action="store_true",
        help="仅清理 build/dist，不打包",
    )
    args = parser.parse_args()
    if args.clean_only:
        clean()
        return 0
    return build()


if __name__ == "__main__":
    raise SystemExit(main())
