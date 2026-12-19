"""基础模块：颜色 / 字体 / 图标转换、事件对象、控件基类（含 Tkinter 风格方法）。"""

from __future__ import annotations

import inspect
import os
import traceback
from typing import Any, Callable

from PyQt5 import sip
from PyQt5.QtCore import QEvent, QObject, QRect, QSize, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QIcon, QPalette
from PyQt5.QtWidgets import (
    QApplication,
    QLabel,
    QWidget,
)

import qfluentwidgets as q
from qfluentwidgets import FluentIcon, FluentIconBase

from . import layout as _layout

# ---------------------------------------------------------------------------
# 默认根窗口
# ---------------------------------------------------------------------------

_default_root = None


def set_default_root(app):
    global _default_root
    _default_root = app


def get_default_root():
    return _default_root


def resolve_host(parent):
    """把 Tkinter 风格的 parent（App / Frame / Card ...）解析为实际承载子控件的 QWidget。"""
    if parent is None:
        parent = get_default_root()
        if parent is None:
            raise RuntimeError(
                "还没有创建根窗口：请先执行 app = ui.App(...)，或在创建控件时传入 parent"
            )
    if hasattr(parent, "_container"):
        return parent._container(), parent
    raise TypeError(f"不支持的父控件类型: {type(parent).__name__}")


# ---------------------------------------------------------------------------
# 颜色 / 字体 / 图标
# ---------------------------------------------------------------------------

def to_color(value) -> QColor:
    if isinstance(value, QColor):
        if not value.isValid():
            raise ValueError("无效的 QColor")
        return QColor(value)
    if isinstance(value, (tuple, list)):
        vals = list(value)
        if len(vals) == 3:
            r, g, b = vals
            a = 255
        elif len(vals) == 4:
            r, g, b, a = vals
        else:
            raise ValueError(f"颜色元组应为 (r, g, b) 或 (r, g, b, a)，收到: {value!r}")
        return QColor(int(r), int(g), int(b), int(a))
    color = QColor(str(value))
    if not color.isValid():
        raise ValueError(f"无法识别的颜色: {value!r}")
    return color


def to_font(spec) -> QFont:
    """把 Tkinter 风格字体（('Microsoft YaHei UI', 12, 'bold') / 'Arial 12' / QFont）转成 QFont。"""
    if isinstance(spec, QFont):
        return QFont(spec)
    font = QFont()
    styles = {"bold", "italic", "underline", "strikeout", "overstrike"}

    def apply_style(low):
        if low == "bold":
            font.setBold(True)
        elif low == "italic":
            font.setItalic(True)
        elif low == "underline":
            font.setUnderline(True)
        elif low in ("strikeout", "overstrike"):
            font.setStrikeOut(True)

    def apply_size(num):
        num = float(num)
        if num < 0:
            font.setPixelSize(int(-num))
        elif num > 0:
            font.setPointSizeF(num)

    if isinstance(spec, (tuple, list)):
        family_set = False
        for part in spec:
            if isinstance(part, str):
                low = part.lower()
                if low in styles:
                    apply_style(low)
                elif not family_set:
                    font.setFamily(part)
                    family_set = True
                else:
                    try:
                        apply_size(part)
                    except ValueError:
                        pass
            elif isinstance(part, (int, float)):
                apply_size(part)
        return font

    if isinstance(spec, str):
        tokens = spec.split()
        if not tokens:
            return font
        first = tokens[0]
        # 只写了字号，例如 "12"
        try:
            apply_size(first)
            return font
        except ValueError:
            font.setFamily(first)
        for token in tokens[1:]:
            low = token.lower()
            if low in styles:
                apply_style(low)
            else:
                try:
                    apply_size(token)
                except ValueError:
                    pass
        return font

    raise TypeError(f"无法识别的 font 写法: {spec!r}（示例: ('Microsoft YaHei UI', 12, 'bold')）")


def to_icon(value):
    """把图标名称（FluentIcon 枚举名，如 'home'）或图片路径转换为可用的图标对象。"""
    if value is None:
        return None
    if isinstance(value, (FluentIconBase, QIcon)):
        return value
    if isinstance(value, str):
        name = value.strip().upper().replace("-", "_").replace(" ", "_")
        member = getattr(FluentIcon, name, None)
        if member is not None:
            return member
        if os.path.isfile(value):
            return QIcon(value)
        raise ValueError(
            f"无法识别的图标: {value!r}。可以传 FluentIcon 名称（如 'home'、'setting'、'add'）或图片文件路径"
        )
    return value


_ANCHOR_ALIGN = {
    "w": Qt.AlignLeft | Qt.AlignVCenter,
    "e": Qt.AlignRight | Qt.AlignVCenter,
    "center": Qt.AlignCenter,
    "c": Qt.AlignCenter,
    "n": Qt.AlignHCenter | Qt.AlignTop,
    "s": Qt.AlignHCenter | Qt.AlignBottom,
    "nw": Qt.AlignLeft | Qt.AlignTop,
    "ne": Qt.AlignRight | Qt.AlignTop,
    "sw": Qt.AlignLeft | Qt.AlignBottom,
    "se": Qt.AlignRight | Qt.AlignBottom,
}


# ---------------------------------------------------------------------------
# 事件对象与回调适配
# ---------------------------------------------------------------------------

class Event:
    """Tkinter 风格的事件对象，传给 bind() 注册的回调。"""

    def __init__(self, widget=None, type=None, **attrs):
        self.widget = widget
        self.type = type
        self.keysym = None
        self.char = ""
        self.num = 0
        self.x = 0
        self.y = 0
        self.width = 0
        self.height = 0
        self.delta = 0
        self.mods = 0
        self.value = None
        self.index = None
        self._key = None
        self.__dict__.update(attrs)

    def __repr__(self):
        return f"<Event type={self.type!r} keysym={self.keysym!r} value={self.value!r}>"


def _accepts_arg(callback) -> bool:
    """判断回调是否接受（至少）一个位置参数。"""
    try:
        sig = inspect.signature(callback)
    except (TypeError, ValueError):
        return True
    for param in sig.parameters.values():
        if param.kind in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.VAR_POSITIONAL,
        ):
            return True
    return False


def invoke(callback, event=None):
    if callback is None:
        return None
    if event is not None and _accepts_arg(callback):
        return callback(event)
    return callback()


# ---------------------------------------------------------------------------
# Tk 事件序列解析
# ---------------------------------------------------------------------------

_KEYSYM_MAP = {
    "Return": (Qt.Key_Return, Qt.Key_Enter),
    "KP_Enter": (Qt.Key_Enter,),
    "Escape": (Qt.Key_Escape,),
    "Tab": (Qt.Key_Tab,),
    "BackSpace": (Qt.Key_Backspace,),
    "Delete": (Qt.Key_Delete,),
    "Insert": (Qt.Key_Insert,),
    "Home": (Qt.Key_Home,),
    "End": (Qt.Key_End,),
    "Prior": (Qt.Key_PageUp,),
    "Page_Up": (Qt.Key_PageUp,),
    "Next": (Qt.Key_PageDown,),
    "Page_Down": (Qt.Key_PageDown,),
    "Up": (Qt.Key_Up,),
    "Down": (Qt.Key_Down,),
    "Left": (Qt.Key_Left,),
    "Right": (Qt.Key_Right,),
    "space": (Qt.Key_Space,),
}
for _i in range(1, 13):
    _KEYSYM_MAP[f"F{_i}"] = (getattr(Qt, f"Key_F{_i}"),)

_QT_KEY_NAMES = {
    Qt.Key_Return: "Return",
    Qt.Key_Enter: "Return",
    Qt.Key_Escape: "Escape",
    Qt.Key_Tab: "Tab",
    Qt.Key_Backspace: "BackSpace",
    Qt.Key_Delete: "Delete",
    Qt.Key_Insert: "Insert",
    Qt.Key_Home: "Home",
    Qt.Key_End: "End",
    Qt.Key_PageUp: "Prior",
    Qt.Key_PageDown: "Next",
    Qt.Key_Up: "Up",
    Qt.Key_Down: "Down",
    Qt.Key_Left: "Left",
    Qt.Key_Right: "Right",
    Qt.Key_Space: "space",
}

# Tk 虚拟事件 -> Qt 信号名（单次连接）
_VIRTUAL_SIGNALS = {
    "<<Click>>": "clicked",
    "<<ComboboxSelected>>": "currentIndexChanged",
    "<<CheckbuttonToggle>>": "toggled",
    "<<SwitchToggle>>": "checkedChanged",
    "<<RadiobuttonToggle>>": "toggled",
    "<<ListboxSelect>>": "currentRowChanged",
    "<<ValueChanged>>": "valueChanged",
    "<<TextChanged>>": "textChanged",
    "<<TabChanged>>": "currentChanged",
    "<<NotebookTabChanged>>": "currentChanged",
}

_MOUSE_EVENTS = {
    "enter": "enter",
    "leave": "leave",
    "motion": "motion",
    "configure": "configure",
    "focusin": "focus_in",
    "focusout": "focus_out",
    "mousewheel": "wheel",
    "wheel": "wheel",
}


def _parse_sequence(sequence: str) -> dict:
    raw = sequence.strip()
    if not (raw.startswith("<") and raw.endswith(">")):
        raise ValueError(f"事件序列格式错误: {sequence!r}")
    inner = raw[1:-1].strip()
    if not inner:
        raise ValueError(f"事件序列格式错误: {sequence!r}")
    tokens = inner.split("-")
    mods = 0
    double = False
    pos = 0
    while pos < len(tokens) - 1:
        tok = tokens[pos].lower()
        if tok in ("control", "ctrl"):
            mods |= int(Qt.ControlModifier)
        elif tok == "shift":
            mods |= int(Qt.ShiftModifier)
        elif tok == "alt":
            mods |= int(Qt.AltModifier)
        elif tok == "double":
            double = True
        else:
            break
        pos += 1
    rest = tokens[pos:]
    head = rest[0].lower() if rest else ""
    tail = rest[-1] if rest else ""

    spec = {"type": None, "button": 0, "keysym": None, "mods": mods, "phase": "press"}

    if head in ("button", "buttonpress"):
        spec["type"] = "mouse_double" if double else "mouse_press"
        spec["button"] = int(tail.replace("button", "") or 1)
        return spec
    if head == "buttonrelease":
        spec["type"] = "mouse_release"
        spec["button"] = int(tail.replace("button", "") or 1)
        return spec
    if head == "double" and len(rest) > 1 and rest[1].lower().startswith("button"):
        spec["type"] = "mouse_double"
        spec["button"] = int(tail.replace("button", "") or 1)
        return spec
    if head in _MOUSE_EVENTS:
        spec["type"] = _MOUSE_EVENTS[head]
        return spec
    if head in ("keypress", "keyrelease"):
        spec["type"] = "key"
        spec["phase"] = "press" if head == "keypress" else "release"
        if len(rest) > 1:
            spec["keysym"] = tail
        return spec
    # 其余视为按键：<Return>、<Up>、<a>、<Control-c> ...
    spec["type"] = "key"
    spec["keysym"] = tail
    return spec


def _qt_keysym(qt_event) -> str:
    name = _QT_KEY_NAMES.get(qt_event.key())
    if name:
        return name
    text = qt_event.text()
    if text and text.isprintable():
        return text
    return ""


def _key_matches(expected: str, event: Event) -> bool:
    if expected in _KEYSYM_MAP:
        return event._key in _KEYSYM_MAP[expected]
    if len(expected) == 1:
        if event.char and event.char.lower() == expected.lower():
            return True
        return (event.keysym or "").lower() == expected.lower()
    return (event.keysym or "").lower() == expected.lower()


class _QtEventFilter(QObject):
    def __init__(self, wrapper):
        super().__init__(wrapper._qwidget)
        self._wrapper = wrapper

    def eventFilter(self, obj, event):
        try:
            self._wrapper._on_qt_event(event)
        except Exception:
            traceback.print_exc()
        return False


# ---------------------------------------------------------------------------
# 控件基类
# ---------------------------------------------------------------------------

class Widget:
    """所有控件的基类，提供 Tkinter 风格的 pack / grid / place / config / bind 等方法。"""

    _manual_virtuals: frozenset = frozenset()

    # ---- 初始化 ----
    def _setup(self, qwidget: QWidget, host: QWidget, parent_obj, options=None):
        self._qwidget = qwidget
        self._host = host
        self._parent_obj = parent_obj
        self._opts = {}
        self._kept = []
        self._bindings = []
        self._virtual_connected = set()
        self._filter = None
        self._destroyed = False
        self._geometry = None
        self._place_info = None
        self._grid_info = None
        self._bg_css = None

        wrappers = getattr(host, "_ewui_wrappers", None)
        if wrappers is None:
            wrappers = []
            host._ewui_wrappers = wrappers
        wrappers.append(self)

        if options:
            self.configure(**options)

    # ---- 子类可重写 ----
    def _container(self):
        raise TypeError(f"{type(self).__name__} 不是容器控件，不能作为父容器")

    def _set_extra(self, key, value) -> bool:
        return False

    def _get_extra(self, key):
        raise KeyError(key)

    # ---- 配置 ----
    def configure(self, **options):
        """修改控件选项，等价于 Tkinter 的 config / configure。"""
        for key, value in options.items():
            if not self._apply_option(key, value):
                if not self._set_extra(key, value):
                    raise TypeError(f"{type(self).__name__} 不支持选项 {key!r}")

    config = configure

    def _apply_option(self, key, value) -> bool:
        qw = self._qwidget
        if key == "text":
            if hasattr(qw, "setText"):
                qw.setText("" if value is None else str(value))
            elif hasattr(qw, "setPlainText"):
                qw.setPlainText("" if value is None else str(value))
            else:
                return False
            self._opts["text"] = value
            return True
        if key == "state":
            self._set_state(value)
            return True
        if key == "width":
            if value in (None, "", 0):
                qw.setMinimumWidth(0)
                qw.setMaximumWidth(16777215)
            else:
                qw.setFixedWidth(int(value))
            self._opts["width"] = value
            return True
        if key == "height":
            if value in (None, "", 0):
                qw.setMinimumHeight(0)
                qw.setMaximumHeight(16777215)
            else:
                qw.setFixedHeight(int(value))
            self._opts["height"] = value
            return True
        if key in ("fg", "foreground"):
            self._apply_fg(value)
            return True
        if key in ("bg", "background"):
            self._apply_bg(value)
            return True
        if key == "font":
            qw.setFont(to_font(value))
            self._opts["font"] = value
            return True
        if key in ("tooltip", "tip"):
            qw.setToolTip("" if value is None else str(value))
            return True
        if key == "cursor":
            if value is None:
                qw.unsetCursor()
            else:
                qw.setCursor(value)
            return True
        return False

    def _set_state(self, value):
        qw = self._qwidget
        state = str(value).lower()
        if state in ("disabled", "disable"):
            qw.setEnabled(False)
        elif state == "readonly":
            qw.setEnabled(True)
            if hasattr(qw, "setReadOnly"):
                qw.setReadOnly(True)
        else:
            qw.setEnabled(True)
            if hasattr(qw, "setReadOnly"):
                qw.setReadOnly(False)
        self._opts["state"] = state

    def _apply_fg(self, value):
        qw = self._qwidget
        color = to_color(value)
        self._opts["fg"] = value
        if hasattr(qw, "setTextColor"):
            try:
                qw.setTextColor(color, color)
                return
            except TypeError:
                pass
        palette = qw.palette()
        for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
            palette.setColor(role, color)
        qw.setPalette(palette)

    def _apply_bg(self, value):
        qw = self._qwidget
        self._opts["bg"] = value
        if value in (None, ""):
            return
        if str(value).lower() == "transparent":
            color = QColor(0, 0, 0, 0)
        else:
            color = to_color(value)

        # 部分 qfluentwidgets 控件（如 Card）支持自定义背景色，优先使用其原生方法
        if hasattr(qw, "setCustomBackgroundColor"):
            try:
                qw.setCustomBackgroundColor(color, color)
                return
            except Exception:
                pass

        name = qw.objectName() or f"_ewui_{id(qw)}"
        qw.setObjectName(name)
        qw.setAttribute(Qt.WA_StyledBackground, True)
        css = f"#{name} {{ background-color: {color.name(QColor.HexArgb)}; }}"
        existing = qw.styleSheet() or ""
        if self._bg_css:
            existing = existing.replace(self._bg_css, "").strip()
        qw.setStyleSheet((existing + "\n" + css).strip())
        self._bg_css = css

    def cget(self, option: str):
        """获取控件选项当前值，等价于 Tkinter 的 cget。"""
        qw = self._qwidget
        if option == "text":
            if hasattr(qw, "text"):
                return qw.text()
            if hasattr(qw, "toPlainText"):
                return qw.toPlainText()
            return self._opts.get("text", "")
        if option == "state":
            if not qw.isEnabled():
                return "disabled"
            if hasattr(qw, "isReadOnly") and qw.isReadOnly():
                return "readonly"
            return "normal"
        if option == "width":
            return qw.width()
        if option == "height":
            return qw.height()
        if option in ("fg", "foreground"):
            return self._opts.get("fg")
        if option in ("bg", "background"):
            return self._opts.get("bg")
        if option == "font":
            return self._opts.get("font", qw.font())
        if option in ("tooltip", "tip"):
            return qw.toolTip()
        try:
            return self._get_extra(option)
        except KeyError:
            raise KeyError(f"{type(self).__name__} 没有选项 {option!r}") from None

    def __setitem__(self, key, value):
        self.configure(**{key: value})

    def __getitem__(self, key):
        return self.cget(key)

    # ---- 几何管理 ----
    def pack(self, **options):
        """Tkinter 风格的 pack 布局。支持 side / fill / expand / padx / pady / ipadx / ipady / anchor。"""
        _layout.pack_widget(self, **options)

    def pack_forget(self):
        _layout.pack_forget(self)

    def grid(self, **options):
        """Tkinter 风格的 grid 布局。支持 row / column / rowspan / columnspan / sticky / padx / pady。"""
        _layout.grid_widget(self, **options)

    def grid_forget(self):
        _layout.grid_forget(self)

    def place(self, **options):
        """Tkinter 风格的 place 绝对定位。支持 x / y / relx / rely / width / height / relwidth / relheight / anchor。"""
        _layout.place_widget(self, **options)

    def place_forget(self):
        _layout.place_forget(self)

    def grid_columnconfigure(self, index, **options):
        _layout.grid_configure(self._container(), index, "column", **options)

    def grid_rowconfigure(self, index, **options):
        _layout.grid_configure(self._container(), index, "row", **options)

    columnconfigure = grid_columnconfigure
    rowconfigure = grid_rowconfigure

    # ---- 事件绑定 ----
    def bind(self, sequence: str, func: Callable, add=None):
        """绑定事件回调。

        支持：
        - Tk 鼠标 / 键盘事件：'<Button-1>'、'<Double-Button-1>'、'<Enter>'、'<Leave>'、'<Return>'、'<KeyPress>' ...
        - 虚拟事件：'<<ComboboxSelected>>'、'<<ListboxSelect>>'、'<<NotebookTabChanged>>'、'<<Click>>' ...
        - 直接写 Qt 信号名（便捷扩展）：'clicked'、'textChanged'、'valueChanged' ...
        """
        if not callable(func):
            raise TypeError("bind() 的第二个参数必须是可调用对象")
        accepts = _accepts_arg(func)
        seq = str(sequence).strip()

        if seq in self._manual_virtuals:
            self._bindings.append({"kind": "manual", "seq": seq, "cb": func, "accepts": accepts})
            return

        signal_name = _VIRTUAL_SIGNALS.get(seq)
        if signal_name is None and not seq.startswith("<"):
            # 允许直接写 Qt 信号名
            signal_name = seq
        if signal_name is not None:
            signal = getattr(self._qwidget, signal_name, None)
            if signal is None:
                raise ValueError(f"{type(self).__name__} 不支持事件 {sequence!r}")
            self._bindings.append({"kind": "virtual", "seq": seq, "cb": func, "accepts": accepts})
            if seq not in self._virtual_connected:
                handler = lambda *args, _seq=seq: self._fire_virtual(_seq, args)
                signal.connect(handler)
                self._kept.append(handler)
                self._virtual_connected.add(seq)
            return

        if seq.startswith("<"):
            spec = _parse_sequence(seq)
            if self._filter is None:
                self._filter = _QtEventFilter(self)
                self._qwidget.installEventFilter(self._filter)
            self._bindings.append(
                {"kind": "filter", "seq": seq, "cb": func, "accepts": accepts, "spec": spec}
            )
            return

        raise ValueError(f"无法识别的事件序列: {sequence!r}")

    def unbind(self, sequence: str = None):
        """解除 bind 绑定；不传参数则解除全部。"""
        if sequence is None:
            self._bindings.clear()
            return
        seq = str(sequence).strip()
        self._bindings = [b for b in self._bindings if b["seq"] != seq]

    def _fire_virtual(self, seq: str, args=()):
        bindings = [b for b in self._bindings if b["seq"] == seq and b["kind"] in ("virtual", "manual")]
        if not bindings:
            return
        event = Event(widget=self, type=seq)
        if args:
            value = args[0]
            event.value = value
            if isinstance(value, int) and not isinstance(value, bool):
                event.index = value
        for binding in bindings:
            try:
                if binding["accepts"]:
                    binding["cb"](event)
                else:
                    binding["cb"]()
            except Exception:
                traceback.print_exc()

    def _on_qt_event(self, qe):
        if not self._bindings:
            return
        t = qe.type()
        kind = None
        button = 0
        keysym = ""
        char = ""
        key_code = None
        mods = int(qe.modifiers()) if hasattr(qe, "modifiers") else 0

        if t == QEvent.KeyPress:
            kind = "key_press"
            keysym = _qt_keysym(qe)
            char = qe.text()
            key_code = qe.key()
        elif t == QEvent.KeyRelease:
            kind = "key_release"
            keysym = _qt_keysym(qe)
            char = qe.text()
            key_code = qe.key()
        elif t in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease, QEvent.MouseButtonDblClick):
            button = {Qt.LeftButton: 1, Qt.MiddleButton: 2, Qt.RightButton: 3}.get(qe.button(), 0)
            if t == QEvent.MouseButtonPress:
                kind = "mouse_press"
            elif t == QEvent.MouseButtonRelease:
                kind = "mouse_release"
            else:
                kind = "mouse_double"
        elif t == QEvent.Enter:
            kind = "enter"
        elif t == QEvent.Leave:
            kind = "leave"
        elif t == QEvent.MouseMove:
            kind = "motion"
        elif t == QEvent.FocusIn:
            kind = "focus_in"
        elif t == QEvent.FocusOut:
            kind = "focus_out"
        elif t == QEvent.Resize:
            kind = "configure"
        elif t == QEvent.Wheel:
            kind = "wheel"
        else:
            return

        event = None
        for binding in list(self._bindings):
            if binding["kind"] != "filter":
                continue
            spec = binding["spec"]
            stype = spec["type"]

            if stype == "key":
                phase = "key_press" if spec.get("phase", "press") == "press" else "key_release"
                if kind != phase:
                    continue
            elif stype != kind:
                continue

            if spec.get("button") and spec["button"] != button:
                continue
            if spec.get("mods") and (mods & spec["mods"]) != spec["mods"]:
                continue

            if event is None:
                event = Event(widget=self, type=kind, keysym=keysym, char=char,
                              num=button, mods=mods)
                event._key = key_code
                if hasattr(qe, "pos"):
                    pos = qe.pos()
                    event.x = pos.x()
                    event.y = pos.y()
                if kind == "configure":
                    size = qe.size()
                    event.width = size.width()
                    event.height = size.height()
                if hasattr(qe, "angleDelta"):
                    event.delta = qe.angleDelta().y()

            if stype == "key" and spec.get("keysym"):
                if not _key_matches(spec["keysym"], event):
                    continue
            try:
                if binding["accepts"]:
                    binding["cb"](event)
                else:
                    binding["cb"]()
            except Exception:
                traceback.print_exc()

    # ---- 常用辅助方法 ----
    def after(self, ms: int, func: Callable = None, *args):
        """延迟执行；不传 func 时阻塞等待（与 Tkinter after 类似）。返回 QTimer 可配合 after_cancel。"""
        ms = int(ms)
        if func is None:
            from PyQt5.QtCore import QEventLoop
            loop = QEventLoop()
            QTimer.singleShot(ms, loop.quit)
            loop.exec_()
            return None

        timer = QTimer(self._qwidget)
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

    def update_idletasks(self):
        QApplication.processEvents()

    def focus_set(self):
        self._qwidget.setFocus()

    focus = focus_set

    def show(self):
        """显示控件。"""
        self._qwidget.show()

    def hide(self):
        """隐藏控件。"""
        self._qwidget.hide()

    def winfo_width(self):
        return self._qwidget.width()

    def winfo_height(self):
        return self._qwidget.height()

    def winfo_reqwidth(self):
        return self._qwidget.sizeHint().width()

    def winfo_reqheight(self):
        return self._qwidget.sizeHint().height()

    def winfo_id(self):
        return int(self._qwidget.winId())

    def winfo_exists(self):
        if self._destroyed:
            return False
        try:
            return not sip.isdeleted(self._qwidget)
        except Exception:
            return False

    def winfo_children(self):
        host = self._container()
        return list(getattr(host, "_ewui_wrappers", []))

    def destroy(self):
        """销毁控件。"""
        if self._destroyed or sip.isdeleted(self._qwidget):
            return
        self._destroyed = True
        if self._geometry and self._geometry[0] == "pack":
            try:
                _layout.pack_forget(self)
            except Exception:
                pass
        elif self._geometry and self._geometry[0] == "grid":
            try:
                _layout.grid_forget(self)
            except Exception:
                pass
        elif self._place_info is not None:
            try:
                _layout.place_forget(self)
            except Exception:
                pass
        self._qwidget.hide()
        self._qwidget.deleteLater()


def after_cancel(timer):
    """取消由 after() 返回的定时器。"""
    if timer is not None:
        try:
            timer.stop()
        except Exception:
            pass


def update_container_padding(container: QWidget, key: str, value) -> None:
    """更新容器内边距（用于 Frame / Card / ScrollFrame 的 padding、padx、pady 配置）。"""
    current = _layout._get_padding(container)
    if key == "padding":
        p = _layout._pair(value)
        new = (p[0], p[1], p[0], p[1])
    elif key == "padx":
        p = _layout._pair(value)
        new = (p[0], p[1], current[2], current[3])
    elif key == "pady":
        p = _layout._pair(value)
        new = (current[0], current[1], p[0], p[1])
    else:
        return
    container._ewui_padding = new
    layout = container.layout()
    if layout is not None:
        left, right, top, bottom = new
        layout.setContentsMargins(int(left), int(top), int(right), int(bottom))
