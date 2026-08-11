# -*- coding: utf-8 -*-
"""热点保活与连接日志。"""

from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any, Callable

from .hotspot import HotspotError, run_ps


def _now() -> str:
    return datetime.now().strftime("%H:%M:%S")


def fetch_snapshot(adapter_name: str = "") -> dict[str, Any]:
    args: list[str] = []
    if adapter_name:
        args.extend(["-AdapterName", adapter_name])
    raw = run_ps("clients_hotspot.ps1", *args, timeout=30)
    line = ""
    for candidate in reversed((raw or "").splitlines()):
        candidate = candidate.strip()
        if candidate.startswith("{") and candidate.endswith("}"):
            line = candidate
            break
    if not line:
        raise HotspotError(f"无法解析热点状态: {raw}")
    return json.loads(line)


def device_key(device: dict[str, Any]) -> str:
    mac = str(device.get("mac") or "").upper()
    hosts = device.get("hostnames") or []
    host = hosts[0] if hosts else ""
    return f"{mac}|{host}"


def format_device(device: dict[str, Any]) -> str:
    mac = device.get("mac") or "?"
    hosts = device.get("hostnames") or []
    if hosts:
        return f"{mac} ({', '.join(str(h) for h in hosts)})"
    return str(mac)


def diff_snapshot(
    snap: dict[str, Any],
    *,
    known: set[str],
    last_state: str,
    last_clients: int,
) -> tuple[list[str], set[str], str, int]:
    """比较快照，返回日志行与更新后的状态。"""
    lines: list[str] = []
    state = str(snap.get("state") or "Unknown")
    clients = int(snap.get("clients") or 0)
    devices = snap.get("devices") or []
    if not isinstance(devices, list):
        devices = []

    current_keys = {device_key(d) for d in devices if isinstance(d, dict)}
    joined = current_keys - known
    left = known - current_keys

    if state != last_state:
        lines.append(f"[{_now()}] 热点状态: {state}")
        last_state = state

    for key in sorted(joined):
        dev = next((d for d in devices if device_key(d) == key), {"mac": key})
        lines.append(f"[{_now()}] + 设备接入: {format_device(dev)}")

    for key in sorted(left):
        mac = key.split("|", 1)[0] or key
        lines.append(f"[{_now()}] - 设备离开: {mac}")

    if clients != last_clients:
        lines.append(f"[{_now()}] 当前连接数: {clients}")
        last_clients = clients

    return lines, current_keys, last_state, last_clients


def keep_alive(
    adapter_name: str,
    ssid: str,
    *,
    interval_sec: float = 3.0,
    should_stop: Callable[[], bool] | None = None,
    on_log: Callable[[str], None] | None = None,
) -> None:
    """
    保持运行并输出连接日志，直到 Ctrl+C 或 should_stop() 为 True。
    """
    def emit(msg: str) -> None:
        if on_log:
            on_log(msg)
        else:
            print(msg)

    emit("=" * 60)
    emit(f"[{_now()}] 热点运行中，按 Ctrl+C 关闭热点并返回")
    emit(f"[{_now()}] SSID={ssid}  出口网卡={adapter_name}")
    emit("=" * 60)

    known: set[str] = set()
    last_state = ""
    last_clients = -1
    tick = 0

    while True:
        if should_stop and should_stop():
            return

        try:
            snap = fetch_snapshot(adapter_name)
        except Exception as exc:
            emit(f"[{_now()}] 状态读取失败: {exc}")
            _interruptible_sleep(interval_sec, should_stop)
            continue

        lines, known, last_state, last_clients = diff_snapshot(
            snap,
            known=known,
            last_state=last_state,
            last_clients=last_clients,
        )
        for line in lines:
            emit(line)

        tick += 1
        if tick % 10 == 0:
            mode = snap.get("mode") or "?"
            emit(
                f"[{_now()}] 心跳: state={last_state} clients={last_clients} mode={mode}"
            )

        if last_state.lower() in ("off", "unknown") and tick > 1:
            emit(f"[{_now()}] 检测到热点已关闭，结束监控。")
            return

        _interruptible_sleep(interval_sec, should_stop)


def _interruptible_sleep(
    seconds: float,
    should_stop: Callable[[], bool] | None = None,
) -> None:
    end = time.time() + seconds
    while time.time() < end:
        if should_stop and should_stop():
            return
        time.sleep(min(0.2, end - time.time()))
