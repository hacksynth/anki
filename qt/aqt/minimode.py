# Copyright: Anki Software, LLC and contributors
# License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html

"""Mini window ("摸鱼") mode.

Shrinks the main window into a small, always-on-top, low-key study window:

- Ctrl+Shift+M (Cmd+Shift+M on macOS) toggles the mode.
- Ctrl+Shift+Space (boss key) instantly minimizes the window.
- The menu bar and top toolbar are hidden, content is zoomed down, and the
  window title becomes a neutral name.
- When the pointer is outside the window it fades out, so it blends into
  the desktop; hovering brings it back to full opacity.
- The mini window's size and position are remembered per profile.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from aqt import gui_hooks
from aqt.qt import *
from aqt.utils import restoreGeom, saveGeom

if TYPE_CHECKING:
    import aqt.main

GEOM_KEY = "miniMode"
DEFAULT_SIZE = (380, 520)
MARGIN = 24
NEUTRAL_TITLE = "Notes"
CONTENT_ZOOM = 0.85
IDLE_OPACITY = 0.35
ACTIVE_OPACITY = 1.0
TOGGLE_SHORTCUT = "Ctrl+Shift+M"
BOSS_SHORTCUT = "Ctrl+Shift+Space"


class MiniMode:
    def __init__(self, mw: aqt.main.AnkiQt) -> None:
        self.mw = mw
        self.active = False
        self._normal_geom: QByteArray | None = None
        self._normal_title = ""
        self._normal_zoom = 1.0
        self._was_maximized = False

        self._fade_timer = QTimer(mw)
        self._fade_timer.setInterval(250)
        qconnect(self._fade_timer.timeout, self._update_opacity)

        self._setup_actions()
        gui_hooks.state_did_change.append(self._on_state_did_change)

    # Setup
    ######################################################################

    def _setup_actions(self) -> None:
        mw = self.mw

        self.toggle_action = QAction("Mini Window (摸鱼模式)", mw)
        self.toggle_action.setCheckable(True)
        self.toggle_action.setShortcut(QKeySequence(TOGGLE_SHORTCUT))
        self.toggle_action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        qconnect(self.toggle_action.triggered, self.toggle)

        self.boss_action = QAction("Hide Instantly (Boss Key)", mw)
        self.boss_action.setShortcut(QKeySequence(BOSS_SHORTCUT))
        self.boss_action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        qconnect(self.boss_action.triggered, self.boss_key)

        view_menu = mw.form.menuqt_accel_view
        view_menu.addSeparator()
        view_menu.addAction(self.toggle_action)
        view_menu.addAction(self.boss_action)

        # Menu bar is hidden in mini mode, so the actions must also live on
        # the window itself for their shortcuts to keep working.
        mw.addAction(self.toggle_action)
        mw.addAction(self.boss_action)

    # Public API
    ######################################################################

    def toggle(self) -> None:
        if self.active:
            self.exit()
        else:
            self.enter()

    def boss_key(self) -> None:
        self.mw.setWindowOpacity(ACTIVE_OPACITY)
        self.mw.showMinimized()

    def enter(self) -> None:
        mw = self.mw
        if self.active or mw.pm.profile is None:
            return
        if mw.windowState() & Qt.WindowState.WindowFullScreen:
            mw.on_toggle_full_screen()

        self.active = True
        self._was_maximized = mw.isMaximized()
        if self._was_maximized:
            mw.showNormal()
        self._normal_geom = mw.saveGeometry()
        self._normal_title = mw.windowTitle()
        self._normal_zoom = mw.web.zoomFactor()

        mw.hide_menubar()
        mw.toolbarWeb.setVisible(False)
        mw.web.setZoomFactor(self._normal_zoom * CONTENT_ZOOM)
        mw.setMinimumSize(260, 260)

        mw.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        mw.show()

        if any(k.startswith(f"{GEOM_KEY}Geometry") for k in mw.pm.profile):
            restoreGeom(mw, GEOM_KEY, default_size=DEFAULT_SIZE)
        else:
            self._place_default()

        self._apply_title()
        self.toggle_action.setChecked(True)
        self._fade_timer.start()
        mw.web.eval("document.documentElement.classList.add('mini-mode');")
        self._set_bottom_class(True)

    def exit(self) -> None:
        mw = self.mw
        if not self.active:
            return
        self.active = False
        self._fade_timer.stop()
        mw.setWindowOpacity(ACTIVE_OPACITY)
        if mw.pm.profile is not None:
            saveGeom(mw, GEOM_KEY)

        mw.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, False)
        mw.show_menubar()
        mw.toolbarWeb.setVisible(True)
        mw.web.setZoomFactor(self._normal_zoom)
        mw.setMinimumSize(0, 0)
        mw.show()

        if self._normal_geom is not None:
            mw.restoreGeometry(self._normal_geom)
        if self._was_maximized:
            mw.showMaximized()
        if self._normal_title:
            mw.setWindowTitle(self._normal_title)

        self.toggle_action.setChecked(False)
        mw.web.eval("document.documentElement.classList.remove('mini-mode');")
        self._set_bottom_class(False)

    def before_close(self) -> None:
        """Save the mini geometry and restore the normal one so the regular
        main-window geometry saved on close is not the tiny window."""
        if self.active:
            self.exit()

    # Internals
    ######################################################################

    def _place_default(self) -> None:
        mw = self.mw
        mw.resize(*DEFAULT_SIZE)
        screen = mw.screen() or QGuiApplication.primaryScreen()
        if not screen:
            return
        area = screen.availableGeometry()
        frame = mw.frameGeometry()
        mw.move(
            area.right() - frame.width() - MARGIN,
            area.bottom() - frame.height() - MARGIN,
        )

    def _set_bottom_class(self, on: bool) -> None:
        bottom = self.mw.bottomWeb
        op = "add" if on else "remove"
        bottom.eval(f"document.documentElement.classList.{op}('mini-mode');")
        # the answer bar's height is measured from its content
        self.mw.progress.single_shot(50, bottom.adjustHeightToFit, False)

    def _apply_title(self) -> None:
        if self.active:
            self.mw.setWindowTitle(NEUTRAL_TITLE)

    def _update_opacity(self) -> None:
        mw = self.mw
        if not self.active or mw.isMinimized():
            return
        hovered = mw.frameGeometry().contains(QCursor.pos())
        focused_popup = QApplication.activePopupWidget() is not None
        modal = QApplication.activeModalWidget() is not None
        target = ACTIVE_OPACITY if (hovered or focused_popup or modal) else IDLE_OPACITY
        current = mw.windowOpacity()
        if abs(current - target) < 0.01:
            return
        # simple ease toward target
        step = 0.25 if target > current else 0.1
        new = current + step if target > current else current - step
        new = min(max(new, IDLE_OPACITY), ACTIVE_OPACITY)
        mw.setWindowOpacity(new)

    def _on_state_did_change(self, new_state: str, old_state: str) -> None:
        if not self.active:
            return
        mw = self.mw
        # leaving review re-shows the toolbar and screens reset titles/zoom
        mw.toolbarWeb.setVisible(False)
        mw.hide_menubar()
        mw.web.setZoomFactor(self._normal_zoom * CONTENT_ZOOM)
        self._apply_title()
        mw.web.eval("document.documentElement.classList.add('mini-mode');")
        self._set_bottom_class(True)
