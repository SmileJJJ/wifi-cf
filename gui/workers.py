# -*- coding: utf-8 -*-
"""后台线程：避免阻塞 UI。"""

from __future__ import annotations

from PyQt5.QtCore import QThread, pyqtSignal

from core import (
    HotspotError,
    diff_snapshot,
    fetch_snapshot,
    list_adapters,
    start_hotspot,
    stop_hotspot,
)
from core.monitor import _now


class ListAdaptersWorker(QThread):
    finished_ok = pyqtSignal(list)
    failed = pyqtSignal(str)

    def run(self) -> None:
        try:
            self.finished_ok.emit(list_adapters())
        except Exception as exc:
            self.failed.emit(str(exc))


class StartHotspotWorker(QThread):
    finished_ok = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, adapter: str, ssid: str, password: str) -> None:
        super().__init__()
        self.adapter = adapter
        self.ssid = ssid
        self.password = password

    def run(self) -> None:
        try:
            result = start_hotspot(self.adapter, self.ssid, self.password)
            self.finished_ok.emit(result)
        except HotspotError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:
            self.failed.emit(str(exc))


class StopHotspotWorker(QThread):
    finished_ok = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, adapter: str = "") -> None:
        super().__init__()
        self.adapter = adapter

    def run(self) -> None:
        try:
            result = stop_hotspot(self.adapter)
            self.finished_ok.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))


class MonitorWorker(QThread):
    log = pyqtSignal(str)
    snapshot = pyqtSignal(dict)
    hotspot_gone = pyqtSignal()

    def __init__(
        self,
        adapter: str,
        ssid: str,
        password: str = "",
        interval_sec: float = 3.0,
        *,
        off_confirm_ticks: int = 3,
        max_auto_restart: int = 5,
    ) -> None:
        super().__init__()
        self.adapter = adapter
        self.ssid = ssid
        self.password = password
        self.interval_sec = interval_sec
        self.off_confirm_ticks = max(1, off_confirm_ticks)
        self.max_auto_restart = max(0, max_auto_restart)
        self._stop = False

    def request_stop(self) -> None:
        self._stop = True

    def run(self) -> None:
        self.log.emit(f"[{_now()}] 开始监控  SSID={self.ssid}  出口={self.adapter}")
        known: set[str] = set()
        last_state = ""
        last_clients = -1
        tick = 0
        off_streak = 0
        restarts = 0

        while not self._stop:
            try:
                snap = fetch_snapshot(self.adapter)
            except Exception as exc:
                self.log.emit(f"[{_now()}] 状态读取失败: {exc}")
                self._sleep()
                continue

            self.snapshot.emit(snap)
            lines, known, last_state, last_clients = diff_snapshot(
                snap,
                known=known,
                last_state=last_state,
                last_clients=last_clients,
            )
            for line in lines:
                self.log.emit(line)

            tick += 1
            state = str(snap.get("state") or "").lower()

            if tick % 10 == 0:
                mode = snap.get("mode") or "?"
                self.log.emit(
                    f"[{_now()}] 心跳: state={last_state} clients={last_clients} mode={mode}"
                )

            if state == "on":
                off_streak = 0
            elif state in ("off", "unknown") and tick > 2:
                off_streak += 1
                if off_streak >= self.off_confirm_ticks:
                    if (
                        self.password
                        and restarts < self.max_auto_restart
                        and not self._stop
                    ):
                        restarts += 1
                        self.log.emit(
                            f"[{_now()}] 热点异常关闭，尝试自动恢复 ({restarts}/{self.max_auto_restart})..."
                        )
                        try:
                            out = start_hotspot(self.adapter, self.ssid, self.password)
                            self.log.emit(f"[{_now()}] 自动恢复成功")
                            if out:
                                self.log.emit(out)
                            off_streak = 0
                            last_state = "On"
                            continue
                        except Exception as exc:
                            self.log.emit(f"[{_now()}] 自动恢复失败: {exc}")
                    self.log.emit(f"[{_now()}] 检测到热点已关闭")
                    self.hotspot_gone.emit()
                    return
            else:
                # InTransition 等中间态不计入关闭
                off_streak = 0

            self._sleep()

    def _sleep(self) -> None:
        import time

        end = time.time() + self.interval_sec
        while time.time() < end and not self._stop:
            time.sleep(min(0.15, end - time.time()))
