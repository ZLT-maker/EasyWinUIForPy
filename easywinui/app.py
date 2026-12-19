"""应用窗口（App）、主题切换与消息弹窗。"""

from __future__ import annotations

import os
import re
import sys
import traceback

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QApplication, QVBoxLayout, QWidget

import qfluentwidgets as q
from qfluentwidgets import FluentWidget

from .base import (
    _accepts_arg,
    get_default_root,
    set_default_root,
    to_color,
)

_GEOMETRY_RE = re.compile(r"^\s*(\d+)x(\d+)(?:([+-]\d+)([+-]\d+))?\s*$")


class App(FluentWidget):
    """应用主窗口（等价于 tkinter.Tk）。

    示例：
        app = ui.App(title="我的应用", width=900, height=600, theme="dark")
        ...
        app.mainloop()
    """

    _qt_app = None

    def __init__(self, title="EasyWinUI", width=900, height=600, theme=None, mica=True,
                 resizable=True, center=True, icon=None, font=None, **kwargs):
        app = QApplication.instance()
        if app is None:
            try:
                QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
                QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
            except Exception:
                pass
            app = QApplication(sys.argv[:1])
        App._qt_app = app

        if theme is not None:
            set_theme(theme)

        super().__init__()

        self.setWindowTitle(str(title))
        self.resize(int(width), int(height))
        self._resizable = (True, True)
        self._close_handler = None

        # 内容区域：子控件都放在这里
        self._content = QWidget(self)
        self._content.setObjectName("ewui_root")
        self._content._ewui_wrappers = []

        # 顶部为系统标题栏预留高度
        title_bar_height = 48
        try:
            title_bar_height = max(40, int(self.titleBar.height()))
        except Exception:
            pass
        self._root_layout = QVBoxLayout(self)
        self._root_layout.setContentsMargins(0, title_bar_height, 0, 0)
        self._root_layout.setSpacing(0)
        self._root_layout.addWidget(self._content)

        try:
            self.setMicaEffectEnabled(bool(mica))
        except Exception:
            pass

        if font is not None:
            from .base import to_font
            self.setFont(to_font(font))

        if not resizable or (isinstance(resizable, (tuple, list)) and not all(resizable)):
            self._resizable = (False, False)
            try:
                self.setResizeEnabled(False)
            except Exception:
                pass

        if icon is not None:
            if isinstance(icon, str) and os.path.isfile(icon):
                self.setWindowIcon(QIcon(icon))
            elif isinstance(icon, QIcon):
                self.setWindowIcon(icon)

        set_default_root(self)
        if center:
            self.center()

    # ---- 容器接口 ----
    def _container(self):
        return self._content

    # ---- 窗口方法 ----
    def title(self, text=None):
        """获取或设置窗口标题。"""
        if text is None:
            return self.windowTitle()
        self.setWindowTitle(str(text))
        return None

    def geometry(self, spec=None):
        """Tkinter 风格设置窗口大小/位置，格式如 '900x600+100+80'。

        注意：不带参数调用时返回 Qt 的 QRect（保证窗口拖动等内部逻辑正常），
        想获取 Tk 风格字符串请使用 winfo_geometry()。
        """
        if spec is None:
            return QWidget.geometry(self)
        match = _GEOMETRY_RE.match(str(spec))
        if not match:
            raise ValueError(f"geometry 格式错误: {spec!r}（示例: '900x600' 或 '900x600+100+80'）")
        w, h = int(match.group(1)), int(match.group(2))
        self.resize(w, h)
        if match.group(3) is not None:
            screen = QApplication.primaryScreen()
            avail = screen.availableGeometry() if screen is not None else None
            xs, ys = match.group(3), match.group(4)
            if xs.startswith("-"):
                px = (avail.width() if avail else 1920) - w + int(xs)
            else:
                px = int(xs)
            if ys.startswith("-"):
                py = (avail.height() if avail else 1080) - h + int(ys)
            else:
                py = int(ys)
            self.move(px, py)
        return None

    def winfo_geometry(self):
        """返回 '宽x高+x+y' 格式的窗口几何信息。"""
        geo = QWidget.geometry(self)
        return f"{self.width()}x{self.height()}+{geo.x()}+{geo.y()}"

    def winfo_width(self):
        return self.width()

    def winfo_height(self):
        return self.height()

    def winfo_x(self):
        return self.x()

    def winfo_y(self):
        return self.y()

    def minsize(self, width=None, height=None):
        if width is None and height is None:
            return (self.minimumWidth(), self.minimumHeight())
        self.setMinimumSize(int(width), int(height))
        return None

    def maxsize(self, width=None, height=None):
        if width is None and height is None:
            return (self.maximumWidth(), self.maximumHeight())
        self.setMaximumSize(int(width), int(height))
        return None

    def resizable(self, width=None, height=None):
        """获取或设置是否允许调整大小（可分别传宽度、高度方向）。"""
        if width is None and height is None:
            return self._resizable
        w = bool(width)
        h = bool(height)
        self._resizable = (w, h)
        try:
            self.setResizeEnabled(w or h)
        except Exception:
            pass
        return None

    def protocol(self, name, func):
        """绑定窗口协议，目前支持 'WM_DELETE_WINDOW'：返回 False 可阻止关闭。"""
        if str(name) != "WM_DELETE_WINDOW":
            raise ValueError("目前仅支持 'WM_DELETE_WINDOW'")
        self._close_handler = func

    def closeEvent(self, event):
        if self._close_handler is not None:
            try:
                result = self._close_handler() if _accepts_arg(self._close_handler) else self._close_handler()
            except Exception:
                traceback.print_exc()
                result = None
            if result is False:
                event.ignore()
                return
        event.accept()

    def center(self):
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        self.move(avail.center().x() - self.width() // 2, avail.center().y() - self.height() // 2)

    def theme(self, name=None):
        """获取或设置主题：'light' / 'dark' / 'auto'。"""
        if name is None:
            return "dark" if q.isDarkTheme() else "light"
        set_theme(name)
        return None

    def attributes(self, name, value=None):
        """窗口属性：'-topmost' 置顶、'-alpha' 透明度、'-fullscreen' 全屏。"""
        name = str(name)
        if name == "-topmost":
            if value is None:
                return bool(self.windowFlags() & Qt.WindowStaysOnTopHint)
            visible = self.isVisible()
            self.setWindowFlag(Qt.WindowStaysOnTopHint, bool(value))
            if visible:
                self.show()
            return None
        if name == "-alpha":
            if value is None:
                return self.windowOpacity()
            self.setWindowOpacity(float(value))
            return None
        if name == "-fullscreen":
            if value is None:
                return self.isFullScreen()
            if value:
                self.showFullScreen()
            else:
                self.showNormal()
            return None
        raise ValueError(f"不支持的窗口属性: {name!r}")

    def iconbitmap(self, path=None):
        if path is None:
            return None
        self.setWindowIcon(QIcon(str(path)))
        return None

    def mainloop(self):
        """显示窗口并启动事件循环。"""
        self.show()
        return QApplication.instance().exec_()

    def quit(self):
        QApplication.instance().quit()

    def destroy(self):
        self.close()
        self.deleteLater()

    def after(self, ms: int, func=None, *args):
        ms = int(ms)
        if func is None:
            from PyQt5.QtCore import QEventLoop
            loop = QEventLoop()
            QTimer.singleShot(ms, loop.quit)
            loop.exec_()
            return None
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.setInterval(ms)

        def runner():
            try:
                func(*args)
            except Exception:
                traceback.print_exc()
        timer.timeout.connect(runner)
        timer.start()
        return timer

    def update(self):
        QApplication.processEvents()

    update_idletasks = update


# ---------------------------------------------------------------------------
# 主题
# ---------------------------------------------------------------------------

_THEME_MAP = {"light": q.Theme.LIGHT, "dark": q.Theme.DARK, "auto": q.Theme.AUTO}


def set_theme(name="auto"):
    """切换全局主题：'light' / 'dark' / 'auto'（跟随系统）。"""
    key = str(name).lower()
    if key not in _THEME_MAP:
        raise ValueError("theme 只能是 'light' / 'dark' / 'auto'")
    q.setTheme(_THEME_MAP[key])


def get_theme():
    return "dark" if q.isDarkTheme() else "light"


def set_theme_color(color):
    """设置强调色，例如 '#0078d4' 或 (0, 120, 212)。"""
    q.setThemeColor(to_color(color))


setTheme = set_theme
setThemeColor = set_theme_color


def mainloop():
    root = get_default_root()
    if root is None:
        raise RuntimeError("还没有创建根窗口：请先执行 app = ui.App(...)")
    return root.mainloop()


# ---------------------------------------------------------------------------
# 消息弹窗
# ---------------------------------------------------------------------------

def _resolve_parent_qwidget(parent):
    if parent is None:
        parent = get_default_root()
    if parent is None:
        return None
    qw = getattr(parent, "_qwidget", None)
    if qw is not None:
        return qw
    if isinstance(parent, QWidget):
        return parent
    return None


def showinfo(title="提示", message="", parent=None):
    """信息提示框。"""
    box = q.MessageBox(str(title), str(message), _resolve_parent_qwidget(parent))
    box.exec_()
    return "ok"


def showwarning(title="警告", message="", parent=None):
    """警告提示框。"""
    box = q.MessageBox(str(title), str(message), _resolve_parent_qwidget(parent))
    box.exec_()
    return "ok"


def showerror(title="错误", message="", parent=None):
    """错误提示框。"""
    box = q.MessageBox(str(title), str(message), _resolve_parent_qwidget(parent))
    box.exec_()
    return "ok"


def askyesno(title="请确认", message="", parent=None):
    """是 / 否确认框：点击确定返回 True，否则返回 False。"""
    box = q.MessageBox(str(title), str(message), _resolve_parent_qwidget(parent))
    return bool(box.exec_())


def askokcancel(title="请确认", message="", parent=None):
    return askyesno(title, message, parent)


info = showinfo
warn = showwarning
warning = showwarning
error = showerror
ask = askyesno
confirm = askyesno
