# -*- coding: utf-8 -*-
"""Windows 热点启动/停止封装：优先移动热点，失败则回退 hostednetwork+ICS。"""

from __future__ import annotations

import ctypes
import sys

from .paths import SCRIPTS_DIR
from .process import run_hidden, run_hidden_capture


class HotspotError(RuntimeError):
    pass


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def require_admin() -> None:
    if is_admin():
        return
    raise HotspotError(
        "需要管理员权限。请右键「以管理员身份运行」终端后再执行本程序。"
    )


def run_ps(script_name: str, *args: str, timeout: int = 90) -> str:
    script = SCRIPTS_DIR / script_name
    if not script.exists():
        raise HotspotError(f"缺少脚本: {script}")

    cmd = [
        "powershell",
        "-NoProfile",
        "-WindowStyle",
        "Hidden",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
        *args,
    ]
    result = run_hidden_capture(cmd, timeout=timeout, check=False)
    stdout = (result.stdout or "").strip()
    stderr = (result.stderr or "").strip()
    if result.returncode != 0:
        detail = stderr or stdout or f"exit={result.returncode}"
        raise HotspotError(detail)
    return stdout


def start_hotspot(adapter_name: str, ssid: str, password: str) -> str:
    """
    在本机创建热点，并把连入设备的流量经 adapter_name 透传上网。
    返回模式说明字符串。
    """
    require_admin()
    if len(password) < 8:
        raise HotspotError("热点密码至少 8 位。")

    try:
        out = run_ps(
            "start_hotspot.ps1",
            "-AdapterName",
            adapter_name,
            "-Ssid",
            ssid,
            "-Password",
            password,
        )
        return out
    except HotspotError as mobile_err:
        try:
            out = run_ps(
                "start_hostednetwork.ps1",
                "-PublicAdapter",
                adapter_name,
                "-Ssid",
                ssid,
                "-Password",
                password,
            )
            return out + f"\n(mobile_hotspot_fallback_reason={mobile_err})"
        except HotspotError as legacy_err:
            raise HotspotError(
                "启动热点失败。\n"
                f"- 移动热点: {mobile_err}\n"
                f"- HostedNetwork+ICS: {legacy_err}"
            ) from legacy_err


def stop_hotspot(adapter_name: str = "") -> str:
    require_admin()
    args: list[str] = []
    if adapter_name:
        args.extend(["-AdapterName", adapter_name])
    out = run_ps("stop_hotspot.ps1", *args)

    run_hidden_capture(
        ["netsh", "wlan", "stop", "hostednetwork"],
        check=False,
    )
    try:
        _disable_all_ics()
    except Exception:
        pass
    return out


def hotspot_status(adapter_name: str = "") -> str:
    args: list[str] = []
    if adapter_name:
        args.extend(["-AdapterName", adapter_name])
    return run_ps("status_hotspot.ps1", *args)


def _disable_all_ics() -> None:
    ps = r"""
$ErrorActionPreference = 'SilentlyContinue'
regsvr32 /s hnetcfg.dll | Out-Null
$net = New-Object -ComObject HNetCfg.HNetShare
foreach ($conn in @($net.EnumEveryConnection)) {
  try { $net.INetSharingConfigurationForINetConnection($conn).DisableSharing() } catch {}
}
"""
    wrapped = (
        "[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false; "
        "$OutputEncoding = [Console]::OutputEncoding; "
        + ps
    )
    run_hidden_capture(
        [
            "powershell",
            "-NoProfile",
            "-WindowStyle",
            "Hidden",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            wrapped,
        ],
        check=False,
    )


def relaunch_as_admin() -> None:
    """若当前非管理员，则触发 UAC 提权重新启动。"""
    if is_admin():
        return
    params = " ".join(f'"{a}"' for a in sys.argv)
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, params, None, 1
    )
    sys.exit(0)
