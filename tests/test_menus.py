"""Interaction tests for the tray / widget menus.

The context menu is built and shown on every right-click, so its text and
check state are covered indirectly by the shared action helpers tested here;
the long-lived tray actions are the ones that used to drift out of sync.
"""

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication                     # noqa: E402

import pulse_monitor as pm                                     # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    return app


def test_tray_labels_and_pin_state(qapp):
    w = pm.PulseWidget()
    try:
        assert w.act_top.text() == pm._("Always on top")
        assert w.act_top.isCheckable()
        assert w.act_pin.text() == pm._("Pin")
        assert w.act_pin.isCheckable()
        assert w.act_pin.isChecked() == w.pinned

        # The tray check state follows the pin, wherever it was toggled from.
        w.toggle_pin()
        assert w.act_pin.isChecked() == w.pinned
        w.toggle_pin()
        assert w.act_pin.isChecked() == w.pinned
    finally:
        w.tray.hide()
        w.hide()
        w.deleteLater()
        qapp.processEvents()

def test_tray_and_context_menus_share_order_and_state(qapp):
    w = pm.PulseWidget()
    menu = w._build_context_menu()
    try:
        context = [a.text() for a in menu.actions() if not a.isSeparator()]
        assert context == [
            pm._("Hide to tray"), pm._("Always on top"), pm._("Pin"),
            pm._("Start on login"), pm._("Language"), pm._("About"),
            pm._("Exit")]

        tray = [a.text() for a in w.tray.contextMenu().actions()
                if not a.isSeparator()]
        assert tray == [
            pm._("Show / Hide"), pm._("Always on top"), pm._("Pin"),
            pm._("Start on login"), pm._("Language"), pm._("About"),
            pm._("Exit")]

        state_actions = [a for a in menu.actions()
                         if a.text() in (pm._("Always on top"), pm._("Pin"),
                                         pm._("Start on login"))]
        assert len(state_actions) == 3
        assert all(a.isCheckable() for a in state_actions)
        assert all(a.isChecked() ==
                   {pm._("Always on top"): w.on_top,
                    pm._("Pin"): w.pinned,
                    pm._("Start on login"): w.autostart}[a.text()]
                   for a in state_actions)
    finally:
        menu.deleteLater()
        w.tray.hide()
        w.hide()
        w.deleteLater()
        qapp.processEvents()
