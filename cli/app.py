# -*- coding: utf-8 -*-
"""命令行入口。"""

from __future__ import annotations

import argparse
import sys

import config
from core import (
    HotspotError,
    choose_adapter,
    hotspot_status,
    is_admin,
    keep_alive,
    list_adapters,
    print_adapters,
    relaunch_as_admin,
    start_hotspot,
    stop_hotspot,
)


def cmd_list(_: argparse.Namespace) -> int:
    adapters = list_adapters()
    print_adapters(adapters)
    return 0


def cmd_start(args: argparse.Namespace) -> int:
    adapters = list_adapters()
    preferred = args.adapter or config.SHARE_ADAPTER
    adapter = choose_adapter(adapters, preferred=preferred)

    print()
    print(f"共享出口网卡 : {adapter.name} ({adapter.interface_description})")
    print(f"热点 SSID     : {config.HOTSPOT_SSID}")
    print(f"热点密码      : {config.HOTSPOT_PASSWORD}")
    print("正在启动热点并配置流量透传...")

    result = start_hotspot(adapter.name, config.HOTSPOT_SSID, config.HOTSPOT_PASSWORD)
    print()
    print("启动成功。")
    print(result)
    print("其他设备连接该 WiFi 后，流量将经所选网卡透传。")

    try:
        keep_alive(adapter.name, config.HOTSPOT_SSID)
    except KeyboardInterrupt:
        print()
        print("收到 Ctrl+C，正在关闭热点...")
        try:
            out = stop_hotspot(adapter.name)
            print("热点已关闭。")
            if out:
                print(out)
        except Exception as exc:
            print(f"关闭热点时出错: {exc}")
        return 0

    try:
        stop_hotspot(adapter.name)
    except Exception:
        pass
    return 0


def cmd_stop(args: argparse.Namespace) -> int:
    adapter = args.adapter or config.SHARE_ADAPTER
    result = stop_hotspot(adapter)
    print("已停止热点。")
    print(result)
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    adapter = args.adapter or config.SHARE_ADAPTER
    print(hotspot_status(adapter))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Windows 热点路由（网卡透传）")
    parser.add_argument(
        "--elevate",
        action="store_true",
        help="非管理员时自动弹出 UAC 提权",
    )
    sub = parser.add_subparsers(dest="command")

    p_list = sub.add_parser("list", help="列出本机网卡")
    p_list.set_defaults(func=cmd_list)

    p_start = sub.add_parser("start", help="启动热点并透传")
    p_start.add_argument("-a", "--adapter", default="", help="共享出口网卡名称")
    p_start.set_defaults(func=cmd_start)

    p_stop = sub.add_parser("stop", help="停止热点")
    p_stop.add_argument("-a", "--adapter", default="", help="启动时使用的出口网卡名称")
    p_stop.set_defaults(func=cmd_stop)

    p_status = sub.add_parser("status", help="查看热点状态")
    p_status.add_argument("-a", "--adapter", default="", help="出口网卡名称")
    p_status.set_defaults(func=cmd_status)

    return parser


def interactive_menu() -> int:
    mapping = {
        "1": cmd_start,
        "2": cmd_stop,
        "3": cmd_status,
        "4": cmd_list,
    }
    while True:
        print()
        print("=== Windows 热点路由 ===")
        print(f"SSID: {config.HOTSPOT_SSID}")
        print("1) 启动热点")
        print("2) 停止热点")
        print("3) 查看状态")
        print("4) 列出网卡")
        print("0) 退出")
        try:
            choice = input("请选择: ").strip()
        except KeyboardInterrupt:
            print("\n已退出。")
            return 0

        if choice == "0":
            print("已退出。")
            return 0
        func = mapping.get(choice)
        if not func:
            print("无效选项。")
            continue
        try:
            func(argparse.Namespace(adapter=""))
        except HotspotError as exc:
            print(f"错误: {exc}")
        except KeyboardInterrupt:
            print("\n已取消当前操作，返回菜单。")


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    if sys.platform != "win32":
        print("本工具仅支持 Windows。")
        return 1

    parser = build_parser()
    args = parser.parse_args(argv)

    needs_admin = args.command in (None, "start", "stop", "status")
    if needs_admin and not is_admin():
        if args.elevate or args.command in (None, "start", "stop"):
            print("当前不是管理员，正在请求提权...")
            relaunch_as_admin()
        else:
            print("警告：未以管理员运行，部分操作可能失败。")

    try:
        if args.command is None:
            return interactive_menu()
        return args.func(args)
    except HotspotError as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\n已取消。")
        return 130
    except Exception as exc:
        print(f"未预期错误: {exc}", file=sys.stderr)
        return 1
