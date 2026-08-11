# -*- coding: utf-8 -*-
"""无窗口子进程封装，避免 GUI/打包后弹出 PowerShell 黑框。"""

from __future__ import annotations

import subprocess
import sys
from typing import Any


def _hidden_kwargs() -> dict[str, Any]:
    if sys.platform != "win32":
        return {}
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = 0  # SW_HIDE
    return {
        "creationflags": flags,
        "startupinfo": startupinfo,
    }


def decode_output(data: bytes | None) -> str:
    """解码子进程输出：优先 UTF-8，失败再回退 UTF-16 / 系统中文编码。"""
    if not data:
        return ""

    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    if data.startswith(b"\xff\xfe"):
        return data.decode("utf-16-le", errors="replace")
    if data.startswith(b"\xfe\xff"):
        return data.decode("utf-16-be", errors="replace")

    # 常见：PowerShell 重定向输出为 UTF-16LE（无 BOM）
    if len(data) >= 4 and data[1] == 0 and data[3] == 0 and data[0] != 0:
        try:
            return data.decode("utf-16-le")
        except UnicodeDecodeError:
            pass

    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        pass

    for enc in ("gbk", "cp936", "mbcs"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def run_hidden(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess:
    """等同 subprocess.run，但在 Windows 上隐藏控制台窗口。"""
    merged = _hidden_kwargs()
    merged.update(kwargs)
    return subprocess.run(cmd, **merged)


def run_hidden_capture(
    cmd: list[str],
    *,
    timeout: int | None = None,
    check: bool = False,
) -> subprocess.CompletedProcess[str]:
    """隐藏窗口执行，并以正确编码返回文本 stdout/stderr。"""
    raw = run_hidden(
        cmd,
        capture_output=True,
        text=False,
        timeout=timeout,
        check=check,
    )
    return subprocess.CompletedProcess(
        args=raw.args,
        returncode=raw.returncode,
        stdout=decode_output(raw.stdout),
        stderr=decode_output(raw.stderr),
    )
