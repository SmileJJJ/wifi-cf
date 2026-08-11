# -*- coding: utf-8 -*-
"""PyQt5 主窗口。"""

from __future__ import annotations

from datetime import datetime

from PyQt5.QtCore import QSize, Qt
from PyQt5.QtGui import QCloseEvent, QFont
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

import config
from core import Adapter, is_admin
from gui.dialogs import ask_yes_no, show_error, show_warning
from gui.styles import APP_STYLE
from gui.workers import (
    ListAdaptersWorker,
    MonitorWorker,
    StartHotspotWorker,
    StopHotspotWorker,
)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("WifiCF")
        # 固定小巧窗口，不允许缩放
        self.setFixedSize(780, 560)

        self._adapters: list[Adapter] = []
        self._running = False
        self._active_adapter = ""
        self._active_ssid = ""
        self._active_password = ""
        self._list_worker: ListAdaptersWorker | None = None
        self._start_worker: StartHotspotWorker | None = None
        self._stop_worker: StopHotspotWorker | None = None
        self._monitor: MonitorWorker | None = None

        self._build_ui()
        self._apply_idle_state()
        self.refresh_adapters()

        if not is_admin():
            self.append_log("警告: 当前不是管理员，启动热点可能会失败。请以管理员身份运行，或使用打包后的 WifiCF.exe（已内置 UAC）。")

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        header = QWidget()
        header.setObjectName("headerBar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 10, 14, 10)
        title = QLabel("WifiCF")
        title.setObjectName("titleLabel")
        title.setAlignment(Qt.AlignCenter)
        header_layout.addWidget(title, 1)
        layout.addWidget(header)

        # 配置区：固定标签列宽，保证三行标题对齐
        cfg_box = QGroupBox("热点配置")
        cfg_box.setObjectName("configBox")
        grid = QGridLayout(cfg_box)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(1, 1)

        self.ssid_edit = QLineEdit(config.HOTSPOT_SSID)
        self.pass_edit = QLineEdit(config.HOTSPOT_PASSWORD)
        self.pass_edit.setEchoMode(QLineEdit.Password)
        self.show_pass_btn = QPushButton("显示")
        self.show_pass_btn.setObjectName("btnSecondary")
        self.show_pass_btn.setFixedWidth(56)
        self.show_pass_btn.clicked.connect(self._toggle_password)

        pass_wrap = QWidget()
        pass_wrap.setStyleSheet("background: transparent;")
        pass_row = QHBoxLayout(pass_wrap)
        pass_row.setContentsMargins(0, 0, 0, 0)
        pass_row.setSpacing(6)
        pass_row.addWidget(self.pass_edit, 1)
        pass_row.addWidget(self.show_pass_btn)

        adapter_wrap = QWidget()
        adapter_wrap.setStyleSheet("background: transparent;")
        adapter_row = QHBoxLayout(adapter_wrap)
        adapter_row.setContentsMargins(0, 0, 0, 0)
        adapter_row.setSpacing(6)
        self.adapter_combo = QComboBox()
        self.adapter_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.setObjectName("btnSecondary")
        self.refresh_btn.setFixedWidth(56)
        self.refresh_btn.clicked.connect(self.refresh_adapters)
        adapter_row.addWidget(self.adapter_combo, 1)
        adapter_row.addWidget(self.refresh_btn)

        label_width = 72
        rows = (
            ("WiFi 名称", self.ssid_edit),
            ("WiFi 密码", pass_wrap),
            ("共享网卡", adapter_wrap),
        )
        for row, (text, widget) in enumerate(rows):
            lab = QLabel(text)
            lab.setObjectName("fieldLabel")
            lab.setFixedWidth(label_width)
            lab.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            grid.addWidget(lab, row, 0)
            grid.addWidget(widget, row, 1)
        layout.addWidget(cfg_box)

        # 操作区
        action_bar = QWidget()
        action_bar.setObjectName("actionBar")
        action_row = QHBoxLayout(action_bar)
        action_row.setContentsMargins(10, 8, 10, 8)
        action_row.setSpacing(8)
        self.status_badge = QLabel("未运行")
        self.status_badge.setObjectName("statusBadge")
        self.status_badge.setFixedWidth(84)
        self.status_badge.setAlignment(Qt.AlignCenter)
        self.status_badge.setProperty("running", False)
        self.clients_label = QLabel("连接数: 0")
        self.clients_label.setObjectName("metaLabel")
        self.clients_label.setFixedWidth(88)
        self.start_btn = QPushButton("启动热点")
        self.start_btn.setObjectName("btnStart")
        self.start_btn.clicked.connect(self.on_start)
        self.stop_btn = QPushButton("停止热点")
        self.stop_btn.setObjectName("btnStop")
        self.stop_btn.clicked.connect(self.on_stop)
        action_row.addWidget(self.status_badge)
        action_row.addWidget(self.clients_label)
        action_row.addStretch(1)
        action_row.addWidget(self.start_btn)
        action_row.addWidget(self.stop_btn)
        layout.addWidget(action_bar)

        body = QHBoxLayout()
        body.setSpacing(10)
        left_box = QGroupBox("连接设备")
        left_box.setObjectName("deviceBox")
        left_layout = QVBoxLayout(left_box)
        left_layout.setContentsMargins(8, 12, 8, 8)
        self.device_list = QListWidget()
        self.device_list.setWordWrap(True)
        self.device_list.setTextElideMode(Qt.ElideNone)
        self.device_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.device_list.setUniformItemSizes(False)
        left_layout.addWidget(self.device_list)
        body.addWidget(left_box, 2)

        right_box = QGroupBox("运行日志")
        right_box.setObjectName("logBox")
        right_layout = QVBoxLayout(right_box)
        right_layout.setContentsMargins(8, 12, 8, 8)
        self.log_view = QTextEdit()
        self.log_view.setObjectName("logView")
        self.log_view.setReadOnly(True)
        log_font = QFont("Microsoft YaHei UI", 10)
        self.log_view.setFont(log_font)
        right_layout.addWidget(self.log_view)
        body.addWidget(right_box, 3)
        layout.addLayout(body, 1)

    def _toggle_password(self) -> None:
        if self.pass_edit.echoMode() == QLineEdit.Password:
            self.pass_edit.setEchoMode(QLineEdit.Normal)
            self.show_pass_btn.setText("隐藏")
        else:
            self.pass_edit.setEchoMode(QLineEdit.Password)
            self.show_pass_btn.setText("显示")

    def append_log(self, text: str) -> None:
        if not text:
            return
        # 保证按行写入，避免异常堆栈整块粘连；字符串保持 Unicode
        for line in str(text).replace("\r\n", "\n").split("\n"):
            if line:
                self.log_view.append(line)
        self.log_view.verticalScrollBar().setValue(
            self.log_view.verticalScrollBar().maximum()
        )

    def refresh_adapters(self) -> None:
        # 刷新前先清空下拉框与当前选中内容
        self._adapters = []
        self.adapter_combo.blockSignals(True)
        self.adapter_combo.clear()
        self.adapter_combo.setCurrentIndex(-1)
        self.adapter_combo.blockSignals(False)
        self.adapter_combo.setEnabled(False)

        self.refresh_btn.setEnabled(False)
        self.append_log(f"[{_ts()}] 正在刷新网卡列表...")
        worker = ListAdaptersWorker()
        self._list_worker = worker
        worker.finished_ok.connect(self._on_adapters_loaded)
        worker.failed.connect(self._on_adapters_failed)
        worker.finished.connect(lambda: self.refresh_btn.setEnabled(True))
        worker.start()

    def _on_adapters_loaded(self, adapters: list) -> None:
        self._adapters = list(adapters)
        self.adapter_combo.blockSignals(True)
        self.adapter_combo.clear()
        preferred = config.SHARE_ADAPTER
        select_index = 0
        for i, a in enumerate(self._adapters):
            self.adapter_combo.addItem(a.display_label(), a.name)
            if preferred and a.name.lower() == preferred.lower():
                select_index = i
            elif not preferred and a.is_recommended and select_index == 0:
                select_index = i
        if self._adapters:
            self.adapter_combo.setCurrentIndex(select_index)
        else:
            self.adapter_combo.setCurrentIndex(-1)
        self.adapter_combo.blockSignals(False)
        if not self._running:
            self.adapter_combo.setEnabled(True)
        self.append_log(f"[{_ts()}] 已加载 {len(self._adapters)} 张网卡")

    def _on_adapters_failed(self, err: str) -> None:
        self._adapters = []
        self.adapter_combo.clear()
        self.adapter_combo.setCurrentIndex(-1)
        if not self._running:
            self.adapter_combo.setEnabled(True)
        self.append_log(f"[{_ts()}] 刷新网卡失败: {err}")
        show_warning(self, "刷新失败", err)

    def on_start(self) -> None:
        if self._running:
            return
        ssid = self.ssid_edit.text().strip()
        password = self.pass_edit.text()
        adapter = self.adapter_combo.currentData() or ""
        if not ssid:
            show_warning(self, "提示", "请填写 WiFi 名称。")
            return
        if len(password) < 8:
            show_warning(self, "提示", "WiFi 密码至少 8 位。")
            return
        if not adapter:
            show_warning(self, "提示", "请选择共享网卡。")
            return

        self._set_busy(True, "正在启动...")
        self.append_log(f"[{_ts()}] 启动热点: SSID={ssid} 出口={adapter}")
        worker = StartHotspotWorker(adapter, ssid, password)
        self._start_worker = worker
        worker.finished_ok.connect(self._on_start_ok)
        worker.failed.connect(self._on_start_failed)
        worker.start()

    def _on_start_ok(self, result: str) -> None:
        self._running = True
        self._active_adapter = self.adapter_combo.currentData() or ""
        self._active_ssid = self.ssid_edit.text().strip()
        self._active_password = self.pass_edit.text()
        self._apply_running_state()
        self.append_log(f"[{_ts()}] 启动成功")
        if result:
            self.append_log(result)
        self._start_monitor()

    def _on_start_failed(self, err: str) -> None:
        self._running = False
        self._apply_idle_state()
        self.append_log(f"[{_ts()}] 启动失败: {err}")
        show_error(self, "启动失败", err)

    def _start_monitor(self) -> None:
        self._stop_monitor()
        mon = MonitorWorker(
            self._active_adapter,
            self._active_ssid or self.ssid_edit.text().strip(),
            password=self._active_password or self.pass_edit.text(),
            interval_sec=3.0,
        )
        self._monitor = mon
        mon.log.connect(self.append_log)
        mon.snapshot.connect(self._on_snapshot)
        mon.hotspot_gone.connect(self._on_hotspot_gone)
        mon.start()

    def _stop_monitor(self) -> None:
        if self._monitor and self._monitor.isRunning():
            self._monitor.request_stop()
            self._monitor.wait(5000)
        self._monitor = None

    def _on_snapshot(self, snap: dict) -> None:
        clients = int(snap.get("clients") or 0)
        self.clients_label.setText(f"连接数: {clients}")
        # 状态文案保持固定长度，避免「On」导致连接数右移
        if self._running:
            self.status_badge.setText("运行中")
        devices = snap.get("devices") or []
        self.device_list.clear()
        if not devices:
            self.device_list.addItem("(暂无设备)")
            return
        for d in devices:
            if not isinstance(d, dict):
                continue
            mac = d.get("mac") or "?"
            hosts = [str(h) for h in (d.get("hostnames") or []) if h]
            text = mac if not hosts else f"{mac}\n{', '.join(hosts)}"
            item = QListWidgetItem(text)
            lines = text.count("\n") + 1
            item.setSizeHint(QSize(0, 18 * lines + 12))
            self.device_list.addItem(item)

    def _on_hotspot_gone(self) -> None:
        if not self._running:
            return
        self.append_log(f"[{_ts()}] 热点已停止，回到空闲状态")
        self._running = False
        self._apply_idle_state()

    def on_stop(self) -> None:
        if not self._running and not self._active_adapter:
            # 仍尝试停止，避免残留
            pass
        self._set_busy(True, "正在停止...")
        self._stop_monitor()
        adapter = self._active_adapter or (self.adapter_combo.currentData() or "")
        self.append_log(f"[{_ts()}] 正在关闭热点...")
        worker = StopHotspotWorker(adapter)
        self._stop_worker = worker
        worker.finished_ok.connect(self._on_stop_ok)
        worker.failed.connect(self._on_stop_failed)
        worker.start()

    def _on_stop_ok(self, result: str) -> None:
        self._running = False
        self._active_adapter = ""
        self._active_ssid = ""
        self._active_password = ""
        self._apply_idle_state()
        self.append_log(f"[{_ts()}] 热点已关闭")
        if result:
            self.append_log(result)
        self.device_list.clear()
        self.clients_label.setText("连接数: 0")

    def _on_stop_failed(self, err: str) -> None:
        self._running = False
        self._apply_idle_state()
        self.append_log(f"[{_ts()}] 停止失败: {err}")
        show_warning(self, "停止失败", err)

    def _set_busy(self, busy: bool, status: str = "") -> None:
        self.start_btn.setEnabled(not busy and not self._running)
        self.stop_btn.setEnabled(not busy and self._running)
        self.refresh_btn.setEnabled(not busy)
        self.adapter_combo.setEnabled(not busy and not self._running)
        self.ssid_edit.setEnabled(not busy and not self._running)
        self.pass_edit.setEnabled(not busy and not self._running)
        if status:
            # 忙碌文案也控制在徽章宽度内
            short = {
                "正在启动...": "启动中",
                "正在停止...": "停止中",
            }.get(status, status)
            self.status_badge.setText(short)
            self._set_status_running(False)

    def _apply_idle_state(self) -> None:
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.refresh_btn.setEnabled(True)
        self.adapter_combo.setEnabled(True)
        self.ssid_edit.setEnabled(True)
        self.pass_edit.setEnabled(True)
        self.status_badge.setText("未运行")
        self._set_status_running(False)

    def _apply_running_state(self) -> None:
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.refresh_btn.setEnabled(False)
        self.adapter_combo.setEnabled(False)
        self.ssid_edit.setEnabled(False)
        self.pass_edit.setEnabled(False)
        self.status_badge.setText("运行中")
        self._set_status_running(True)

    def _set_status_running(self, running: bool) -> None:
        self.status_badge.setProperty("running", running)
        # 动态属性变更后需刷新样式
        self.status_badge.style().unpolish(self.status_badge)
        self.status_badge.style().polish(self.status_badge)
        self.status_badge.update()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._running:
            ok = ask_yes_no(
                self,
                "退出确认",
                "热点仍在运行，关闭窗口将停止热点。\n确定退出吗？",
                default_no=True,
                danger_confirm=True,
            )
            if not ok:
                event.ignore()
                return
            self._stop_monitor()
            try:
                from core import stop_hotspot

                stop_hotspot(self._active_adapter)
            except Exception:
                pass
        else:
            self._stop_monitor()
        event.accept()


def _ts() -> str:
    return datetime.now().strftime("%H:%M:%S")


def create_app() -> tuple[QApplication, MainWindow]:
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)
    window = MainWindow()
    return app, window
