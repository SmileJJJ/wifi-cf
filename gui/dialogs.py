# -*- coding: utf-8 -*-
"""与主界面风格一致的柔和弹窗。"""

from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QMessageBox, QWidget

from gui.styles import DIALOG_STYLE


def _styled_box(
    parent: QWidget | None,
    icon: QMessageBox.Icon,
    title: str,
    text: str,
    buttons: QMessageBox.StandardButtons,
    default: QMessageBox.StandardButton = QMessageBox.NoButton,
    *,
    yes_style: str = "btnDialogPrimary",
) -> QMessageBox:
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setIcon(icon)
    box.setText(text)
    box.setStandardButtons(buttons)
    if default != QMessageBox.NoButton:
        box.setDefaultButton(default)
    box.setStyleSheet(DIALOG_STYLE)
    box.setWindowFlag(Qt.WindowContextHelpButtonHint, False)

    mapping = {
        QMessageBox.Yes: ("确定", yes_style),
        QMessageBox.No: ("取消", "btnDialogSecondary"),
        QMessageBox.Ok: ("好的", "btnDialogPrimary"),
        QMessageBox.Cancel: ("取消", "btnDialogSecondary"),
    }
    for std, (label, obj) in mapping.items():
        btn = box.button(std)
        if btn is not None:
            btn.setText(label)
            btn.setObjectName(obj)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    return box


def ask_yes_no(
    parent: QWidget | None,
    title: str,
    text: str,
    *,
    default_no: bool = True,
    danger_confirm: bool = False,
) -> bool:
    box = _styled_box(
        parent,
        QMessageBox.Question,
        title,
        text,
        QMessageBox.Yes | QMessageBox.No,
        QMessageBox.No if default_no else QMessageBox.Yes,
        yes_style="btnDialogDanger" if danger_confirm else "btnDialogPrimary",
    )
    return box.exec_() == QMessageBox.Yes


def show_warning(parent: QWidget | None, title: str, text: str) -> None:
    box = _styled_box(
        parent,
        QMessageBox.Warning,
        title,
        text,
        QMessageBox.Ok,
        QMessageBox.Ok,
    )
    box.exec_()


def show_error(parent: QWidget | None, title: str, text: str) -> None:
    box = _styled_box(
        parent,
        QMessageBox.Critical,
        title,
        text,
        QMessageBox.Ok,
        QMessageBox.Ok,
    )
    box.exec_()
