# -*- coding: utf-8 -*-
"""小巧柔和的界面样式。"""

APP_STYLE = """
QWidget {
    background: #f4f6f8;
    color: #3a4553;
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 12px;
}
QMainWindow, QDialog {
    background: #f4f6f8;
}
QWidget#headerBar {
    background: #c5d4e4;
    border: 1px solid #8fa6bd;
    border-radius: 10px;
}
QLabel#titleLabel {
    font-size: 26px;
    font-weight: 700;
    letter-spacing: 0.5px;
    color: #2f4558;
    background: transparent;
}
QLabel#fieldLabel {
    color: #5f7388;
    font-weight: 600;
    background: transparent;
    font-size: 12px;
}
QGroupBox {
    border: 1px solid #e0e7ef;
    border-radius: 10px;
    margin-top: 12px;
    padding: 14px 12px 12px 12px;
    background: #ffffff;
    font-weight: 600;
    font-size: 12px;
    color: #6b7c8f;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #6b7c8f;
    background: transparent;
}
/* 热点配置：浅蓝灰 */
QGroupBox#configBox {
    background: #eaf2f8;
    border: 1px solid #d2e0ec;
}
QGroupBox#configBox::title {
    background: transparent;
    color: #5a738c;
}
/* 连接设备：浅薄荷绿 */
QGroupBox#deviceBox {
    background: #eaf6f0;
    border: 1px solid #d0e8db;
}
QGroupBox#deviceBox::title {
    background: transparent;
    color: #4f7a63;
}
/* 运行日志：浅暖灰 */
QGroupBox#logBox {
    background: #f3efe8;
    border: 1px solid #e5ddd0;
}
QGroupBox#logBox::title {
    background: transparent;
    color: #7a6d5a;
}
/* 操作条 */
QWidget#actionBar {
    background: #eef1f6;
    border: 1px solid #dde3ec;
    border-radius: 10px;
}
QLineEdit, QComboBox {
    background: #ffffff;
    border: 1px solid #d5deea;
    border-radius: 6px;
    padding: 6px 10px;
    min-height: 16px;
    font-size: 12px;
    color: #3a4553;
    selection-background-color: #9db7d4;
}
QLineEdit:focus, QComboBox:focus {
    border: 1px solid #a8bfd6;
    background: #ffffff;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    border: 1px solid #d5deea;
    selection-background-color: #e8eef5;
    selection-color: #3a4553;
    outline: 0;
    font-size: 12px;
}
QPushButton {
    border: none;
    border-radius: 6px;
    padding: 6px 14px;
    font-weight: 600;
    font-size: 12px;
}
QPushButton#btnStart {
    background: #5ea886;
    color: white;
    min-width: 84px;
}
QPushButton#btnStart:hover { background: #4f9675; }
QPushButton#btnStart:disabled { background: #b7d0c3; color: #f5faf7; }
QPushButton#btnStop {
    background: #c98484;
    color: white;
    min-width: 84px;
}
QPushButton#btnStop:hover { background: #b87373; }
QPushButton#btnStop:disabled { background: #dbc0c0; color: #faf5f5; }
QPushButton#btnSecondary {
    background: #ffffff;
    color: #5a6b7d;
    border: 1px solid #d5deea;
}
QPushButton#btnSecondary:hover { background: #f3f6f9; }
QTextEdit#logView {
    background: #faf7f2;
    color: #4a5563;
    border: 1px solid #e5ddd0;
    border-radius: 8px;
    font-family: "Microsoft YaHei UI", "Cascadia Mono", Consolas, monospace;
    font-size: 11px;
    padding: 8px;
}
QLabel#statusBadge {
    background: #e2e8f0;
    border: 1px solid #c8d2de;
    border-radius: 10px;
    padding: 4px 6px;
    font-weight: 700;
    color: #4a5568;
    font-size: 12px;
}
QLabel#statusBadge[running="true"] {
    background: #d8f0e4;
    border: 1px solid #8fc9ab;
    color: #1f6b47;
}
QLabel#metaLabel {
    color: #5a6778;
    font-weight: 600;
    background: transparent;
    font-size: 12px;
}
QListWidget {
    background: #f5fbf7;
    border: 1px solid #d0e8db;
    border-radius: 8px;
    padding: 4px;
    outline: 0;
    font-size: 11px;
    color: #3f5a4c;
}
QListWidget::item {
    padding: 6px 8px;
    border-radius: 5px;
    margin: 2px 0;
    min-height: 18px;
}
QListWidget::item:selected {
    background: #d7eee3;
    color: #2f5543;
}
QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #c5d0dc;
    border-radius: 4px;
    min-height: 20px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar:horizontal {
    background: transparent;
    height: 8px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #c5d0dc;
    border-radius: 4px;
    min-width: 20px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}
"""

DIALOG_STYLE = """
QMessageBox {
    background: #f4f6f8;
    color: #3a4553;
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 12px;
}
QMessageBox QLabel {
    color: #4a5563;
    background: transparent;
    font-size: 12px;
    min-width: 260px;
}
QMessageBox QPushButton {
    border: none;
    border-radius: 6px;
    padding: 6px 16px;
    font-weight: 600;
    font-size: 12px;
    min-width: 72px;
    min-height: 26px;
}
QMessageBox QPushButton#btnDialogPrimary {
    background: #5ea886;
    color: white;
}
QMessageBox QPushButton#btnDialogPrimary:hover {
    background: #4f9675;
}
QMessageBox QPushButton#btnDialogSecondary {
    background: #e8eef5;
    color: #5a6b7d;
    border: 1px solid #d5deea;
}
QMessageBox QPushButton#btnDialogSecondary:hover {
    background: #dde6f0;
}
QMessageBox QPushButton#btnDialogDanger {
    background: #c98484;
    color: white;
}
QMessageBox QPushButton#btnDialogDanger:hover {
    background: #b87373;
}
"""
