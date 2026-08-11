# -*- coding: utf-8 -*-
"""枚举本机网卡。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from .process import run_hidden_capture

_VIRTUAL_HINT = re.compile(
    r"VMware|Virtual Ethernet|Hyper-V|WARP|VPN|TAP-|TUN\b|WireGuard|ZeroTier|Hamachi|vEthernet|Docker|WSL",
    re.I,
)


@dataclass
class Adapter:
    name: str
    status: str
    mac: str
    if_index: int
    interface_description: str

    @property
    def is_up(self) -> bool:
        return self.status.lower() == "up"

    @property
    def is_virtual(self) -> bool:
        blob = f"{self.name} {self.interface_description}"
        return bool(_VIRTUAL_HINT.search(blob))

    @property
    def is_recommended(self) -> bool:
        return self.is_up and not self.is_virtual

    def display_label(self) -> str:
        flag = "UP" if self.is_up else self.status
        tag = ""
        if self.is_recommended:
            tag = " [推荐]"
        elif self.is_virtual:
            tag = " [虚拟]"
        return f"{self.name}  ({flag})  {self.interface_description}{tag}"


def list_adapters() -> list[Adapter]:
    """列出物理/可用网卡（排除回环等）。"""
    ps = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
Get-NetAdapter |
  Where-Object {
    $_.InterfaceDescription -notmatch 'Loopback|Pseudo-Interface|Teredo|ISATAP|Bluetooth'
  } |
  Sort-Object { if ($_.Status -eq 'Up') { 0 } else { 1 } }, Name |
  Select-Object Name, Status, MacAddress, ifIndex, InterfaceDescription |
  ConvertTo-Json -Compress
"""
    result = run_hidden_capture(
        [
            "powershell",
            "-NoProfile",
            "-WindowStyle",
            "Hidden",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            ps,
        ],
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "无法枚举网卡，请确认以管理员运行。")

    raw = (result.stdout or "").strip()
    if not raw:
        return []

    data = json.loads(raw)
    if isinstance(data, dict):
        data = [data]

    adapters: list[Adapter] = []
    for item in data:
        adapters.append(
            Adapter(
                name=str(item.get("Name", "")),
                status=str(item.get("Status", "")),
                mac=str(item.get("MacAddress") or ""),
                if_index=int(item.get("ifIndex") or 0),
                interface_description=str(item.get("InterfaceDescription") or ""),
            )
        )

    adapters.sort(
        key=lambda a: (
            0 if a.is_recommended else 1 if a.is_up else 2,
            a.name.lower(),
        )
    )
    return adapters


def print_adapters(adapters: list[Adapter]) -> None:
    print()
    print("本机网卡列表：")
    print("  提示: 请选已联网的物理网卡（如「以太网」）。不要选 Cloudflare WARP / VMware 等虚拟网卡。")
    print("-" * 78)
    for i, a in enumerate(adapters, start=1):
        flag = "UP" if a.is_up else a.status
        tag = ""
        if a.is_recommended:
            tag = "  << 推荐"
        elif a.is_virtual:
            tag = "  (虚拟/不推荐)"
        print(
            f"  [{i}] {a.name:<24} {flag:<12} {a.mac:<20} {a.interface_description}{tag}"
        )
    print("-" * 78)


def choose_adapter(adapters: list[Adapter], preferred: str = "") -> Adapter:
    if not adapters:
        raise RuntimeError("未发现可用网卡。")

    if preferred:
        for a in adapters:
            if a.name.lower() == preferred.lower():
                return a
        raise RuntimeError(f"配置中的网卡未找到: {preferred}")

    print_adapters(adapters)
    while True:
        raw = input("请选择要共享上网（透传流量）的网卡编号: ").strip()
        if not raw.isdigit():
            print("请输入数字编号。")
            continue
        idx = int(raw)
        if not (1 <= idx <= len(adapters)):
            print("编号超出范围，请重试。")
            continue
        chosen = adapters[idx - 1]
        if chosen.is_virtual:
            confirm = input(
                f"「{chosen.name}」是虚拟网卡，移动热点常会失败。仍要继续？(y/N): "
            ).strip().lower()
            if confirm not in ("y", "yes"):
                continue
        if not chosen.is_up:
            confirm = input(
                f"「{chosen.name}」当前未连接。仍要继续？(y/N): "
            ).strip().lower()
            if confirm not in ("y", "yes"):
                continue
        return chosen
