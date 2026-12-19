"""常用控件：Label / Button / Entry / Text / Checkbutton / Radiobutton / Combobox ...

全部使用 Tkinter 风格的构造方法与操作接口。
"""

from __future__ import annotations

from PyQt5.QtCore import QSize, Qt
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import QLabel, QLineEdit, QPlainTextEdit, QSizePolicy, QWidget

import qfluentwidgets as q

from .base import (
    Event,
    Widget,
    _accepts_arg,
    resolve_host,
    to_color,
    to_icon,
)
from .variables import BooleanVar, DoubleVar, IntVar, StringVar


def _maybe_text_parent(parent, text):
    """允许 Label("文本") 这种只传文本的简写。"""
    if isinstance(parent, str) and not text:
        return None, parent
    return parent, text


def _invoke_command(widget, callback, accepts, **event_attrs):
    if callback is None:
        return
    if accepts:
        callback(Event(widget=widget, **event_attrs))
    else:
        callback()


def _bind_text_variable(wrapper, var, get_text, set_text, change_signal, overwrite=True):
    """把 Variable 与文本型控件双向绑定。"""
    state = {"sync": False}

    def from_var(v):
        if state["sync"]:
            return
        value = "" if v.get() is None else str(v.get())
        if get_text() == value:
            return
        state["sync"] = True
        try:
            set_text(value)
        finally:
            state["sync"] = False

    if overwrite:
        initial = "" if var.get() is None else str(var.get())
        state["sync"] = True
        try:
            set_text(initial)
        finally:
            state["sync"] = False
    var._attach(from_var)

    def from_widget(*_args):
        if state["sync"]:
            return
        state["sync"] = True
        try:
            var.set(get_text())
        finally:
            state["sync"] = False

    change_signal.connect(from_widget)
    wrapper._kept.append(from_widget)


# ---------------------------------------------------------------------------
# Label
# ---------------------------------------------------------------------------

_LABEL_STYLES = {
    "body": q.BodyLabel,
    "normal": q.BodyLabel,
    "default": q.BodyLabel,
    "strong": q.StrongBodyLabel,
    "bold": q.StrongBodyLabel,
    "caption": q.CaptionLabel,
    "small": q.CaptionLabel,
    "subtitle": q.SubtitleLabel,
    "title": q.TitleLabel,
    "heading": q.TitleLabel,
    "large": q.LargeTitleLabel,
    "display": q.DisplayLabel,
}

_TEXT_ALIGN = {
    "left": Qt.AlignLeft | Qt.AlignVCenter,
    "center": Qt.AlignCenter,
    "right": Qt.AlignRight | Qt.AlignVCenter,
}


class Label(Widget):
    """文本标签。style 可选: body / strong / caption / subtitle / title / large / display。"""

    def __init__(self, parent=None, text="", textvariable=None, style="body", **options):
        parent, text = _maybe_text_parent(parent, text)
        host, parent_obj = resolve_host(parent)
        cls = _LABEL_STYLES.get(str(style).lower(), q.BodyLabel)
        qw = cls(host)
        anchor = options.pop("anchor", None)
        wraplength = options.pop("wraplength", None)
        justify = options.pop("justify", None)
        self._textvariable = textvariable
        self._setup(qw, host, parent_obj, options)
        qw.setText("" if text is None else str(text))
        if anchor is not None:
            self._apply_anchor(anchor)
        if wraplength is not None:
            self._set_extra("wraplength", wraplength)
        if justify is not None:
            qw.setAlignment(_TEXT_ALIGN.get(str(justify).lower(), Qt.AlignLeft | Qt.AlignVCenter))
        if textvariable is not None:
            def on_var(var):
                qw.setText("" if var.get() is None else str(var.get()))
            on_var(textvariable)
            textvariable._attach(on_var)

    def _apply_anchor(self, anchor):
        align = _TEXT_ALIGN.get(str(anchor).lower())
        if align is not None:
            self._qwidget.setAlignment(align)

    def _set_extra(self, key, value):
        qw = self._qwidget
        if key == "anchor":
            self._apply_anchor(value)
            return True
        if key == "wraplength":
            wrap = bool(value)
            qw.setWordWrap(wrap)
            if isinstance(value, (int, float)) and value > 0:
                qw.setMaximumWidth(int(value))
            elif not wrap:
                qw.setMaximumWidth(16777215)
            return True
        if key == "justify":
            qw.setAlignment(_TEXT_ALIGN.get(str(value).lower(), Qt.AlignLeft | Qt.AlignVCenter))
            return True
        return False

    def _get_extra(self, key):
        if key == "wraplength":
            return self._qwidget.wordWrap()
        raise KeyError(key)

    def set_text(self, text):
        self._qwidget.setText("" if text is None else str(text))


# ---------------------------------------------------------------------------
# Button
# ---------------------------------------------------------------------------

_BUTTON_STYLES = {
    "default": q.PushButton,
    "standard": q.PushButton,
    "secondary": q.PushButton,
    "primary": q.PrimaryPushButton,
    "accent": q.PrimaryPushButton,
    "filled": q.PrimaryPushButton,
    "subtle": q.TransparentPushButton,
    "transparent": q.TransparentPushButton,
    "ghost": q.TransparentPushButton,
    "pill": q.PillPushButton,
    "link": q.HyperlinkButton,
    "hyperlink": q.HyperlinkButton,
}


class Button(Widget):
    """按钮。style='primary'（或 primary=True）为强调按钮，另支持 subtle / pill / link。"""

    def __init__(self, parent=None, text="", command=None, primary=False, style="default", icon=None, **options):
        parent, text = _maybe_text_parent(parent, text)
        host, parent_obj = resolve_host(parent)
        if primary and str(style).lower() == "default":
            style = "primary"
        cls = _BUTTON_STYLES.get(str(style).lower(), q.PushButton)
        qw = cls(host)
        self._setup(qw, host, parent_obj, options)
        qw.setText("" if text is None else str(text))
        if icon is not None:
            icon_obj = to_icon(icon)
            if hasattr(qw, "setIcon") and icon_obj is not None:
                qw.setIcon(icon_obj)
                self._icon = icon_obj
        if command is not None:
            accepts = _accepts_arg(command)
            if accepts:
                def handler(*_args):
                    command(Event(widget=self, type="command"))
            else:
                def handler(*_args):
                    command()
            qw.clicked.connect(handler)
            self._kept.append(handler)

    def invoke(self):
        self._qwidget.click()

    def _set_extra(self, key, value):
        if key == "icon":
            icon_obj = to_icon(value)
            if hasattr(self._qwidget, "setIcon") and icon_obj is not None:
                self._qwidget.setIcon(icon_obj)
            return True
        return False


# ---------------------------------------------------------------------------
# Entry
# ---------------------------------------------------------------------------

class Entry(Widget):
    """单行输入框。show='*' 时使用密码输入框。"""

    def __init__(self, parent=None, text="", textvariable=None, placeholder="", show=None,
                 clear_button=True, **options):
        parent, text = _maybe_text_parent(parent, text)
        host, parent_obj = resolve_host(parent)
        qw = q.PasswordLineEdit(host) if show else q.LineEdit(host)
        self._textvariable = textvariable
        self._setup(qw, host, parent_obj, options)
        qw.setText("" if text is None else str(text))
        if placeholder:
            qw.setPlaceholderText(str(placeholder))
        if clear_button:
            qw.setClearButtonEnabled(True)
        if show and show is not True and str(show) != "*":
            qw.setEchoMode(QLineEdit.Password)
            self._echo_char = str(show)[0]
        if textvariable is not None:
            _bind_text_variable(self, textvariable, qw.text, qw.setText, qw.textChanged)

    def get(self):
        return self._qwidget.text()

    def set(self, value):
        self._qwidget.setText("" if value is None else str(value))

    def insert(self, index, text):
        qw = self._qwidget
        content = str(text)
        if index in ("end", "insert"):
            pos = len(qw.text())
        else:
            pos = max(0, int(index))
        qw.setCursorPosition(pos)
        qw.insert(content)

    def delete(self, first, last=None):
        qw = self._qwidget
        cur = qw.text()
        n = len(cur)

        def to_pos(spec, default):
            if spec is None:
                return default
            if spec == "end":
                return n
            return max(0, min(n, int(spec)))

        a = to_pos(first, 0)
        b = to_pos(last, a + 1) if last is not None else a + 1
        if a >= b:
            return
        qw.setText(cur[:a] + cur[b:])

    def icursor(self, index):
        self._qwidget.setCursorPosition(max(0, int(index)))

    def select_range(self, start, end):
        cur = self._qwidget.text()
        s = len(cur) if start == "end" else max(0, int(start))
        e = len(cur) if end == "end" else max(0, int(end))
        self._qwidget.setSelection(s, max(0, e - s))

    def select_all(self):
        self._qwidget.selectAll()

    def _set_extra(self, key, value):
        qw = self._qwidget
        if key == "placeholder":
            qw.setPlaceholderText("" if value is None else str(value))
            return True
        if key == "show":
            qw.setEchoMode(QLineEdit.Password if value else QLineEdit.Normal)
            return True
        return False

    def _get_extra(self, key):
        if key == "placeholder":
            return self._qwidget.placeholderText()
        raise KeyError(key)


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------

class Text(Widget):
    """多行文本框，接口仿 Tkinter.Text（get / insert / delete，支持 'end'、'1.0' 等索引）。"""

    def __init__(self, parent=None, text="", placeholder="", width=None, height=None, **options):
        host, parent_obj = resolve_host(parent)
        qw = q.PlainTextEdit(host)
        self._setup(qw, host, parent_obj, options)
        if width is not None:
            qw.setFixedWidth(int(width))
        if height is not None:
            qw.setFixedHeight(int(height))
        elif "height" not in options:
            qw.setMinimumHeight(100)
        if text:
            qw.setPlainText(str(text))
        if placeholder:
            qw.setPlaceholderText(str(placeholder))

    def _offset(self, index, is_end=False):
        qw = self._qwidget
        content = qw.toPlainText()
        if index is None:
            return len(content)
        if isinstance(index, int):
            return max(0, min(len(content), index))
        s = str(index).strip()
        if s == "end":
            return len(content)
        if s == "insert":
            return qw.textCursor().position()
        if s.startswith("end"):
            tail = s[3:].strip()
            if tail:
                try:
                    return max(0, min(len(content), len(content) + int(tail)))
                except ValueError:
                    return len(content)
            return len(content)
        if "." in s:
            line_s, col_s = s.split(".", 1)
            try:
                line = int(line_s) - 1
                col = int(col_s)
            except ValueError:
                return 0 if not is_end else len(content)
            lines = content.split("\n")
            line = max(0, min(line, len(lines) - 1)) if lines else 0
            off = sum(len(item) + 1 for item in lines[:line]) + col
            return max(0, min(len(content), off))
        try:
            return max(0, min(len(content), int(s)))
        except ValueError:
            return 0

    def get(self, first="1.0", last="end"):
        content = self._qwidget.toPlainText()
        a = self._offset(first)
        b = self._offset(last, is_end=True)
        if a == 0 and b >= len(content):
            return content
        if a >= b:
            return ""
        return content[a:b]

    def insert(self, index, text):
        qw = self._qwidget
        content = str(text)
        if index in ("end", "insert"):
            cursor = qw.textCursor()
            cursor.movePosition(cursor.End)
            cursor.insertText(content)
        else:
            off = self._offset(index)
            cursor = qw.textCursor()
            cursor.setPosition(off)
            cursor.insertText(content)

    def delete(self, first, last=None):
        qw = self._qwidget
        content = qw.toPlainText()
        a = self._offset(first)
        if last is None:
            if a >= len(content):
                return
            b = min(len(content), a + 1)
        else:
            b = self._offset(last, is_end=True)
        if a >= b:
            return
        cursor = qw.textCursor()
        cursor.setPosition(a)
        cursor.setPosition(b, cursor.KeepAnchor)
        cursor.removeSelectedText()

    def set(self, text):
        self._qwidget.setPlainText("" if text is None else str(text))

    def clear(self):
        self._qwidget.clear()

    def see(self, index):
        qw = self._qwidget
        off = self._offset(index)
        cursor = qw.textCursor()
        cursor.setPosition(off)
        qw.setTextCursor(cursor)
        qw.ensureCursorVisible()

    def _set_extra(self, key, value):
        if key == "placeholder":
            self._qwidget.setPlaceholderText("" if value is None else str(value))
            return True
        if key == "wrap":
            mode = str(value).lower()
            if mode in ("word",):
                self._qwidget.setLineWrapMode(QPlainTextEdit.WidgetWidth)
            elif mode in ("none", "off"):
                self._qwidget.setLineWrapMode(QPlainTextEdit.NoWrap)
            return True
        return False

    def _get_extra(self, key):
        if key == "placeholder":
            return self._qwidget.placeholderText()
        raise KeyError(key)


# ---------------------------------------------------------------------------
# Checkbutton / Radiobutton / Switch
# ---------------------------------------------------------------------------

class Checkbutton(Widget):
    """复选框，对应 Tkinter.Checkbutton；支持 variable / onvalue / offvalue / command。"""

    def __init__(self, parent=None, text="", variable=None, command=None,
                 onvalue=1, offvalue=0, checked=None, **options):
        parent, text = _maybe_text_parent(parent, text)
        host, parent_obj = resolve_host(parent)
        qw = q.CheckBox(host)
        self._variable = variable
        self._onvalue = onvalue
        self._offvalue = offvalue
        self._command = command
        self._command_accepts = _accepts_arg(command) if command is not None else False
        self._syncing = False
        self._setup(qw, host, parent_obj, options)
        qw.setText("" if text is None else str(text))
        if variable is not None:
            self._init_from_variable()
        elif checked is not None:
            qw.setChecked(bool(checked))
        qw.toggled.connect(self._on_toggled)

    def _matches(self, value):
        if isinstance(self._variable, BooleanVar):
            return bool(value) == bool(self._onvalue)
        return value == self._onvalue or str(value) == str(self._onvalue)

    def _init_from_variable(self):
        self._syncing = True
        try:
            self._qwidget.setChecked(self._matches(self._variable.get()))
        finally:
            self._syncing = False
        self._variable._attach(self._from_variable)

    def _from_variable(self, var):
        if self._syncing:
            return
        checked = self._matches(var.get())
        if self._qwidget.isChecked() == checked:
            return
        self._syncing = True
        try:
            self._qwidget.setChecked(checked)
        finally:
            self._syncing = False

    def _on_toggled(self, checked):
        if self._syncing:
            return
        if self._variable is not None:
            self._syncing = True
            try:
                self._variable.set(self._onvalue if checked else self._offvalue)
            finally:
                self._syncing = False
        _invoke_command(self, self._command, self._command_accepts,
                        type="command", value=bool(checked), checked=bool(checked))

    def get(self):
        return bool(self._qwidget.isChecked())

    def set(self, value=True):
        self._qwidget.setChecked(bool(value))

    def toggle(self):
        self._qwidget.click()

    def select(self):
        self._qwidget.setChecked(True)

    def deselect(self):
        self._qwidget.setChecked(False)

    def invoke(self):
        self._qwidget.click()


class Radiobutton(Widget):
    """单选框，对应 Tkinter.Radiobutton；多个单选按钮共享同一个 variable 即可分组。"""

    def __init__(self, parent=None, text="", variable=None, value=1, command=None, **options):
        parent, text = _maybe_text_parent(parent, text)
        host, parent_obj = resolve_host(parent)
        qw = q.RadioButton(host)
        self._variable = variable
        self._command = command
        self._command_accepts = _accepts_arg(command) if command is not None else False
        self._syncing = False
        if isinstance(variable, BooleanVar):
            value = bool(value)
        elif isinstance(variable, IntVar):
            value = int(value)
        elif isinstance(variable, DoubleVar):
            value = float(value)
        elif isinstance(variable, StringVar):
            value = str(value)
        self._value = value
        self._setup(qw, host, parent_obj, options)
        qw.setText("" if text is None else str(text))
        if variable is not None:
            self._init_from_variable()
        elif bool(value):
            qw.setChecked(True)
        qw.toggled.connect(self._on_toggled)

    def _init_from_variable(self):
        self._syncing = True
        try:
            self._qwidget.setChecked(self._variable.get() == self._value)
        finally:
            self._syncing = False
        self._variable._attach(self._from_variable)

    def _from_variable(self, var):
        if self._syncing:
            return
        checked = var.get() == self._value
        if self._qwidget.isChecked() == checked:
            return
        self._syncing = True
        try:
            self._qwidget.setChecked(checked)
        finally:
            self._syncing = False

    def _on_toggled(self, checked):
        if self._syncing:
            return
        if checked and self._variable is not None:
            self._syncing = True
            try:
                self._variable.set(self._value)
            finally:
                self._syncing = False
        if checked:
            _invoke_command(self, self._command, self._command_accepts,
                            type="command", value=self._value, checked=True)

    def get(self):
        return bool(self._qwidget.isChecked())

    def set(self, checked=True):
        self._qwidget.setChecked(bool(checked))

    def invoke(self):
        self._qwidget.click()

    select = invoke


class Switch(Widget):
    """WinUI 风格开关，接口与 Checkbutton 一致。"""

    def __init__(self, parent=None, text="", variable=None, command=None,
                 onvalue=True, offvalue=False, checked=False, **options):
        parent, text = _maybe_text_parent(parent, text)
        host, parent_obj = resolve_host(parent)
        qw = q.SwitchButton(host)
        self._variable = variable
        self._onvalue = onvalue
        self._offvalue = offvalue
        self._command = command
        self._command_accepts = _accepts_arg(command) if command is not None else False
        self._syncing = False
        self._setup(qw, host, parent_obj, options)
        self._apply_text_option(text)
        if variable is not None:
            self._init_from_variable()
        else:
            qw.setChecked(bool(checked))
        qw.checkedChanged.connect(self._on_checked)

    def _apply_text_option(self, value):
        # qfluentwidgets 的 SwitchButton 默认会在 On/Off 之间切换文字，
        # 这里把开/关文字都设为用户文本，从而固定显示“夜间模式”这类标签。
        qw = self._qwidget
        text = "" if value is None else str(value)
        qw.setOnText(text)
        qw.setOffText(text)
        qw.setText(text)
        self._opts["text"] = value
        label = getattr(qw, "label", None)
        if label is not None:
            label.setVisible(bool(text))

    def _apply_option(self, key, value):
        if key == "text":
            self._apply_text_option(value)
            return True
        return super()._apply_option(key, value)

    def _matches(self, value):
        if isinstance(self._variable, BooleanVar):
            return bool(value) == bool(self._onvalue)
        return value == self._onvalue or str(value) == str(self._onvalue)

    def _init_from_variable(self):
        self._syncing = True
        try:
            self._qwidget.setChecked(self._matches(self._variable.get()))
        finally:
            self._syncing = False
        self._variable._attach(self._from_variable)

    def _from_variable(self, var):
        if self._syncing:
            return
        checked = self._matches(var.get())
        if self._qwidget.isChecked() == checked:
            return
        self._syncing = True
        try:
            self._qwidget.setChecked(checked)
        finally:
            self._syncing = False

    def _on_checked(self, checked):
        if self._syncing:
            return
        if self._variable is not None:
            self._syncing = True
            try:
                self._variable.set(self._onvalue if checked else self._offvalue)
            finally:
                self._syncing = False
        _invoke_command(self, self._command, self._command_accepts,
                        type="command", value=bool(checked), checked=bool(checked))

    def get(self):
        return bool(self._qwidget.isChecked())

    def set(self, value=True):
        self._qwidget.setChecked(bool(value))

    def toggle(self):
        self._qwidget.toggleChecked()

    def select(self):
        self._qwidget.setChecked(True)

    def deselect(self):
        self._qwidget.setChecked(False)

    invoke = toggle


# ---------------------------------------------------------------------------
# Combobox
# ---------------------------------------------------------------------------

class Combobox(Widget):
    """下拉选择框，对应 ttk.Combobox；editable=True 时可输入。"""

    def __init__(self, parent=None, values=(), textvariable=None, command=None,
                 editable=False, placeholder=None, **options):
        host, parent_obj = resolve_host(parent)
        self._editable = bool(editable)
        qw = q.EditableComboBox(host) if editable else q.ComboBox(host)
        self._variable = textvariable
        self._command = command
        self._command_accepts = _accepts_arg(command) if command is not None else False
        self._syncing = False
        self._values = [str(v) for v in values]
        self._setup(qw, host, parent_obj, options)
        if placeholder is not None:
            qw.setPlaceholderText(str(placeholder))
        qw.blockSignals(True)
        qw.addItems(self._values)
        qw.blockSignals(False)
        if textvariable is not None:
            self._init_from_variable()
        qw.currentTextChanged.connect(self._on_text_changed)

    def _init_from_variable(self):
        value = "" if self._variable.get() is None else str(self._variable.get())
        if value != "":
            self._apply_text(value, update_var=False)
        self._variable._attach(self._from_variable)

    def _from_variable(self, var):
        if self._syncing:
            return
        value = "" if var.get() is None else str(var.get())
        if self._qwidget.currentText() == value:
            return
        self._apply_text(value, update_var=False)

    def _apply_text(self, value, update_var=True):
        qw = self._qwidget
        idx = qw.findText(value)
        self._syncing = True
        try:
            if idx >= 0:
                qw.setCurrentIndex(idx)
            elif self._editable:
                qw.setText(value)
        finally:
            self._syncing = False
        if update_var and self._variable is not None:
            self._variable.set(qw.currentText())

    def _on_text_changed(self, text):
        if self._syncing:
            return
        if self._variable is not None:
            self._syncing = True
            try:
                self._variable.set(text)
            finally:
                self._syncing = False
        _invoke_command(self, self._command, self._command_accepts,
                        type="combobox", index=self._qwidget.currentIndex(), value=text)

    def get(self):
        return self._qwidget.currentText()

    def set(self, value):
        self._apply_text("" if value is None else str(value))

    def current(self, index=None):
        if index is None:
            return self._qwidget.currentIndex()
        qw = self._qwidget
        self._syncing = True
        try:
            qw.setCurrentIndex(int(index))
        finally:
            self._syncing = False
        if self._variable is not None:
            self._variable.set(qw.currentText())
        return None

    def set_values(self, values):
        self._values = [str(v) for v in values]
        qw = self._qwidget
        self._syncing = True
        try:
            qw.clear()
            qw.addItems(self._values)
        finally:
            self._syncing = False
        if self._variable is not None:
            self._from_variable(self._variable)

    def _set_extra(self, key, value):
        if key == "values":
            self.set_values(list(value or []))
            return True
        if key == "placeholder":
            self._qwidget.setPlaceholderText("" if value is None else str(value))
            return True
        return False

    def _get_extra(self, key):
        if key == "values":
            return tuple(self._values)
        if key == "current":
            return self._qwidget.currentIndex()
        if key == "placeholder":
            return self._qwidget.placeholderText()
        raise KeyError(key)


# ---------------------------------------------------------------------------
# Spinbox / DoubleSpinbox
# ---------------------------------------------------------------------------

class Spinbox(Widget):
    """整数微调框。"""

    def __init__(self, parent=None, from_=0, to=100, increment=1, textvariable=None,
                 command=None, value=None, **options):
        host, parent_obj = resolve_host(parent)
        qw = q.SpinBox(host)
        self._variable = textvariable
        self._command = command
        self._command_accepts = _accepts_arg(command) if command is not None else False
        self._syncing = False
        self._setup(qw, host, parent_obj, options)
        qw.setRange(int(from_), int(to))
        qw.setSingleStep(max(1, int(increment)))
        init = value
        if init is None and textvariable is not None:
            init = int(textvariable.get())
        if init is not None:
            self._syncing = True
            try:
                qw.setValue(int(init))
            finally:
                self._syncing = False
        if textvariable is not None:
            textvariable._attach(self._from_variable)
        qw.valueChanged.connect(self._on_changed)

    def _from_variable(self, var):
        if self._syncing:
            return
        try:
            target = int(var.get())
        except (TypeError, ValueError):
            target = 0
        if self._qwidget.value() == target:
            return
        self._syncing = True
        try:
            self._qwidget.setValue(target)
        finally:
            self._syncing = False

    def _on_changed(self, val):
        if self._syncing:
            return
        if self._variable is not None:
            self._syncing = True
            try:
                self._variable.set(val)
            finally:
                self._syncing = False
        _invoke_command(self, self._command, self._command_accepts,
                        type="value", index=val, value=val)

    def get(self):
        return int(self._qwidget.value())

    def set(self, value):
        target = int(value)
        self._syncing = True
        try:
            self._qwidget.setValue(target)
        finally:
            self._syncing = False
        if self._variable is not None:
            self._variable.set(target)

    def _set_extra(self, key, value):
        qw = self._qwidget
        if key == "from_":
            qw.setMinimum(int(value))
            return True
        if key == "to":
            qw.setMaximum(int(value))
            return True
        if key == "increment":
            qw.setSingleStep(max(1, int(value)))
            return True
        return False

    def _get_extra(self, key):
        qw = self._qwidget
        if key == "from_":
            return qw.minimum()
        if key == "to":
            return qw.maximum()
        if key == "increment":
            return qw.singleStep()
        raise KeyError(key)


class DoubleSpinbox(Widget):
    """浮点数微调框。"""

    def __init__(self, parent=None, from_=0.0, to=100.0, increment=1.0, decimals=2,
                 textvariable=None, command=None, value=None, **options):
        host, parent_obj = resolve_host(parent)
        qw = q.DoubleSpinBox(host)
        self._variable = textvariable
        self._command = command
        self._command_accepts = _accepts_arg(command) if command is not None else False
        self._syncing = False
        self._setup(qw, host, parent_obj, options)
        qw.setDecimals(int(decimals))
        qw.setRange(float(from_), float(to))
        qw.setSingleStep(float(increment))
        init = value
        if init is None and textvariable is not None:
            init = float(textvariable.get())
        if init is not None:
            self._syncing = True
            try:
                qw.setValue(float(init))
            finally:
                self._syncing = False
        if textvariable is not None:
            textvariable._attach(self._from_variable)
        qw.valueChanged.connect(self._on_changed)

    def _from_variable(self, var):
        if self._syncing:
            return
        try:
            target = float(var.get())
        except (TypeError, ValueError):
            target = 0.0
        if abs(self._qwidget.value() - target) < 1e-9:
            return
        self._syncing = True
        try:
            self._qwidget.setValue(target)
        finally:
            self._syncing = False

    def _on_changed(self, val):
        if self._syncing:
            return
        if self._variable is not None:
            self._syncing = True
            try:
                self._variable.set(val)
            finally:
                self._syncing = False
        _invoke_command(self, self._command, self._command_accepts,
                        type="value", value=val)

    def get(self):
        return float(self._qwidget.value())

    def set(self, value):
        target = float(value)
        self._syncing = True
        try:
            self._qwidget.setValue(target)
        finally:
            self._syncing = False
        if self._variable is not None:
            self._variable.set(target)

    def _set_extra(self, key, value):
        qw = self._qwidget
        if key == "from_":
            qw.setMinimum(float(value))
            return True
        if key == "to":
            qw.setMaximum(float(value))
            return True
        if key == "increment":
            qw.setSingleStep(float(value))
            return True
        if key == "decimals":
            qw.setDecimals(int(value))
            return True
        return False

    def _get_extra(self, key):
        qw = self._qwidget
        if key == "from_":
            return qw.minimum()
        if key == "to":
            return qw.maximum()
        if key == "increment":
            return qw.singleStep()
        if key == "decimals":
            return qw.decimals()
        raise KeyError(key)


# ---------------------------------------------------------------------------
# Scale / Slider
# ---------------------------------------------------------------------------

class Scale(Widget):
    """滑块。命令回调可接收事件对象（event.value 为当前数值），也可不接收参数。"""

    def __init__(self, parent=None, from_=0, to=100, value=None, orient="horizontal",
                 variable=None, command=None, **options):
        host, parent_obj = resolve_host(parent)
        qw = q.Slider(host)
        self._variable = variable
        self._command = command
        self._command_accepts = _accepts_arg(command) if command is not None else False
        self._syncing = False
        self._setup(qw, host, parent_obj, options)
        qw.setOrientation(Qt.Horizontal if str(orient).lower().startswith("h") else Qt.Vertical)
        qw.setRange(int(from_), int(to))
        init = value
        if init is None and variable is not None:
            init = int(variable.get())
        if init is not None:
            self._syncing = True
            try:
                qw.setValue(int(init))
            finally:
                self._syncing = False
        if variable is not None:
            variable._attach(self._from_variable)
        qw.valueChanged.connect(self._on_changed)

    def _from_variable(self, var):
        if self._syncing:
            return
        try:
            target = int(var.get())
        except (TypeError, ValueError):
            target = 0
        if self._qwidget.value() == target:
            return
        self._syncing = True
        try:
            self._qwidget.setValue(target)
        finally:
            self._syncing = False

    def _on_changed(self, val):
        if self._syncing:
            return
        if self._variable is not None:
            self._syncing = True
            try:
                self._variable.set(val)
            finally:
                self._syncing = False
        _invoke_command(self, self._command, self._command_accepts,
                        type="value", value=val)

    def get(self):
        return int(self._qwidget.value())

    def set(self, value):
        target = int(value)
        self._syncing = True
        try:
            self._qwidget.setValue(target)
        finally:
            self._syncing = False
        if self._variable is not None:
            self._variable.set(target)

    def _set_extra(self, key, value):
        qw = self._qwidget
        if key == "from_":
            qw.setMinimum(int(value))
            return True
        if key == "to":
            qw.setMaximum(int(value))
            return True
        return False

    def _get_extra(self, key):
        qw = self._qwidget
        if key == "from_":
            return qw.minimum()
        if key == "to":
            return qw.maximum()
        raise KeyError(key)


Slider = Scale


# ---------------------------------------------------------------------------
# Progressbar / ProgressRing
# ---------------------------------------------------------------------------

class Progressbar(Widget):
    """进度条。mode='determinate' 为确定进度，mode='indeterminate' 为不确定（滚动）进度。"""

    def __init__(self, parent=None, mode="determinate", maximum=100, value=0, **options):
        host, parent_obj = resolve_host(parent)
        mode_l = str(mode).lower()
        self._mode = "indeterminate" if mode_l in ("indeterminate", "infinite", "marquee") else "determinate"
        if self._mode == "indeterminate":
            qw = q.IndeterminateProgressBar(host)
        else:
            qw = q.ProgressBar(host)
        self._setup(qw, host, parent_obj, options)
        if self._mode == "determinate":
            qw.setRange(0, int(maximum))
            qw.setValue(int(value))
        else:
            qw.start()

    def get(self):
        if self._mode == "determinate":
            return int(self._qwidget.value())
        return 0

    def set(self, value):
        if self._mode == "determinate":
            self._qwidget.setValue(int(value))

    def start(self):
        if self._mode == "indeterminate":
            self._qwidget.start()

    def stop(self):
        if self._mode == "indeterminate":
            self._qwidget.stop()

    def step(self, amount=1):
        if self._mode != "determinate":
            return
        qw = self._qwidget
        maximum = max(1, qw.maximum())
        val = (qw.value() + int(amount)) % (maximum + 1)
        qw.setValue(val)

    def _set_extra(self, key, value):
        if key == "maximum":
            if self._mode == "determinate":
                self._qwidget.setMaximum(int(value))
            return True
        if key == "value":
            self.set(value)
            return True
        return False

    def _get_extra(self, key):
        if key == "maximum":
            return self._qwidget.maximum() if self._mode == "determinate" else 0
        if key == "value":
            return self.get()
        if key == "mode":
            return self._mode
        raise KeyError(key)


class ProgressRing(Widget):
    """圆环形加载指示器（不确定进度）。"""

    def __init__(self, parent=None, size=64, **options):
        host, parent_obj = resolve_host(parent)
        options.setdefault("width", size)
        options.setdefault("height", size)
        qw = q.ProgressRing(host)
        self._setup(qw, host, parent_obj, options)
        if hasattr(qw, "start"):
            qw.start()

    def start(self):
        if hasattr(self._qwidget, "start"):
            self._qwidget.start()

    def stop(self):
        if hasattr(self._qwidget, "stop"):
            self._qwidget.stop()


# ---------------------------------------------------------------------------
# Listbox
# ---------------------------------------------------------------------------

class Listbox(Widget):
    """列表框，接口仿 Tkinter.Listbox。"""

    def __init__(self, parent=None, values=(), command=None, **options):
        host, parent_obj = resolve_host(parent)
        qw = q.ListWidget(host)
        self._command = command
        self._command_accepts = _accepts_arg(command) if command is not None else False
        self._setup(qw, host, parent_obj, options)
        if values:
            qw.addItems([str(v) for v in values])
        if command is not None:
            qw.currentRowChanged.connect(self._on_row_changed)

    def _parse_index(self, spec, default=None):
        count = self._qwidget.count()
        if spec is None:
            return default
        if isinstance(spec, str):
            s = spec.strip().lower()
            if s == "end":
                return count - 1
            if s.startswith("end"):
                tail = s[3:].strip()
                if tail:
                    try:
                        return count - 1 + int(tail)
                    except ValueError:
                        return count - 1
                return count - 1
            return int(s)
        return int(spec)

    def _item_text(self, row):
        item = self._qwidget.item(row)
        return item.text() if item is not None else ""

    def _on_row_changed(self, index):
        if index is None or index < 0:
            return
        _invoke_command(self, self._command, self._command_accepts,
                        type="listbox", index=index, value=self._item_text(index))

    def insert(self, index, *elements):
        qw = self._qwidget
        if not elements:
            return
        items = [str(e) for e in elements]
        if isinstance(index, str) and index.strip().lower() == "end":
            qw.addItems(items)
            return
        pos = self._parse_index(index, qw.count())
        pos = max(0, min(qw.count(), pos))
        for offset, text in enumerate(items):
            qw.insertItem(pos + offset, text)

    def delete(self, first, last=None):
        qw = self._qwidget
        count = qw.count()
        if count == 0:
            return
        a = self._parse_index(first, 0)
        if last is None:
            b = a
        else:
            b = self._parse_index(last, count - 1)
        a = max(0, min(count - 1, a))
        b = max(0, min(count - 1, b))
        if a > b:
            a, b = b, a
        for row in range(b, a - 1, -1):
            qw.takeItem(row)

    def get(self, first=None, last=None):
        qw = self._qwidget
        count = qw.count()
        if first is None:
            return tuple(self._item_text(i) for i in range(count))
        if last is None:
            row = max(0, min(count - 1, self._parse_index(first, 0)))
            return self._item_text(row)
        a = max(0, min(count - 1, self._parse_index(first, 0)))
        b = max(0, min(count - 1, self._parse_index(last, count - 1)))
        if a > b:
            a, b = b, a
        return tuple(self._item_text(i) for i in range(a, b + 1))

    def curselection(self):
        row = self._qwidget.currentRow()
        return (row,) if row >= 0 else ()

    def selection_set(self, index):
        self._qwidget.setCurrentRow(self._parse_index(index, 0))

    def activate(self, index):
        row = max(0, min(self._qwidget.count() - 1, self._parse_index(index, 0)))
        self._qwidget.setCurrentRow(row)
        item = self._qwidget.item(row)
        if item is not None:
            self._qwidget.scrollToItem(item)

    def see(self, index):
        row = max(0, min(self._qwidget.count() - 1, self._parse_index(index, 0)))
        item = self._qwidget.item(row)
        if item is not None:
            self._qwidget.scrollToItem(item)

    def size(self):
        return self._qwidget.count()

    def clear(self):
        self._qwidget.clear()

    def _set_extra(self, key, value):
        if key == "values":
            self._qwidget.clear()
            self._qwidget.addItems([str(v) for v in (value or [])])
            return True
        return False

    def _get_extra(self, key):
        if key == "values":
            return tuple(self._item_text(i) for i in range(self._qwidget.count()))
        raise KeyError(key)


# ---------------------------------------------------------------------------
# Separator / Image
# ---------------------------------------------------------------------------

class Separator(Widget):
    """分隔线，orient='horizontal' 或 'vertical'。"""

    def __init__(self, parent=None, orient="horizontal", **options):
        host, parent_obj = resolve_host(parent)
        horizontal = str(orient).lower().startswith("h")
        qw = q.HorizontalSeparator(host) if horizontal else q.VerticalSeparator(host)
        if horizontal:
            qw.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        else:
            qw.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self._setup(qw, host, parent_obj, options)


class Image(Widget):
    """图片控件，file 传图片路径。"""

    def __init__(self, parent=None, file=None, keep_aspect=True, **options):
        host, parent_obj = resolve_host(parent)
        qw = QLabel(host)
        qw.setAlignment(Qt.AlignCenter)
        self._image_file = None
        self._keep_aspect = bool(keep_aspect)
        self._setup(qw, host, parent_obj, options)
        if file is not None:
            self.load(file)

    def load(self, path=None, width=None, height=None):
        if path is None:
            path = self._image_file
        if path is None:
            return
        self._image_file = path
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            raise FileNotFoundError(f"无法加载图片: {path!r}")
        w = int(width) if width else None
        h = int(height) if height else None
        if w is None:
            raw_w = self._opts.get("width")
            if raw_w not in (None, "", 0):
                w = int(raw_w)
        if h is None:
            raw_h = self._opts.get("height")
            if raw_h not in (None, "", 0):
                h = int(raw_h)
        if w and h:
            if self._keep_aspect:
                pixmap = pixmap.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            else:
                pixmap = pixmap.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        elif w:
            pixmap = pixmap.scaledToWidth(w, Qt.SmoothTransformation)
        elif h:
            pixmap = pixmap.scaledToHeight(h, Qt.SmoothTransformation)
        self._qwidget.setPixmap(pixmap)

    def _set_extra(self, key, value):
        if key == "file":
            self.load(value)
            return True
        return False

    def _get_extra(self, key):
        if key == "file":
            return self._image_file
        raise KeyError(key)
