"""Tkinter 风格的变量对象：StringVar / IntVar / DoubleVar / BooleanVar。"""

from __future__ import annotations

from typing import Any, Callable


class Variable:
    """变量基类：支持 get() / set() / trace_add()，可绑定到控件。"""

    _default = None

    def __init__(self, master=None, value=None, name=None):
        # 允许 StringVar("初始值") 这种简写：第一个位置参数不是窗口/控件时当作初始值
        if master is not None and not hasattr(master, "_container") and value is None:
            value, master = master, None
        self._master = master
        self._name = name
        self._watchers: list[Callable[["Variable"], Any]] = []
        self._value = self._coerce(self._default if value is None else value)

    def _coerce(self, value):
        return value

    def get(self):
        """返回当前值。"""
        return self._value

    def set(self, value):
        """设置新值并通知所有监听者。"""
        self._value = self._coerce(value)
        self._notify()

    def _notify(self):
        for callback in list(self._watchers):
            callback(self)

    def _attach(self, callback):
        if callback not in self._watchers:
            self._watchers.append(callback)

    def _detach(self, callback):
        if callback in self._watchers:
            self._watchers.remove(callback)

    def trace_add(self, mode: str, callback: Callable[["Variable"], Any]):
        """监听变量变化，mode 通常为 'write'。返回可用于 trace_remove 的标识。"""
        self._attach(callback)
        return (mode, callback)

    def trace(self, mode: str, callback: Callable[["Variable"], Any]):
        """旧版 Tk 写法，等价于 trace_add。"""
        return self.trace_add(mode, callback)

    def trace_remove(self, mode: str, callback):
        self._detach(callback)

    def trace_info(self):
        return [("write", callback) for callback in self._watchers]

    def initialize(self, value):
        """设置初始值但不触发监听回调。"""
        self._value = self._coerce(value)

    def __str__(self):
        return str(self._value)

    def __repr__(self):
        return f"{type(self).__name__}(value={self._value!r})"


class StringVar(Variable):
    _default = ""

    def _coerce(self, value):
        return "" if value is None else str(value)


class IntVar(Variable):
    _default = 0

    def _coerce(self, value):
        if value is None or value == "":
            return 0
        try:
            return int(value)
        except (TypeError, ValueError):
            try:
                return int(float(value))
            except (TypeError, ValueError):
                return 0


class DoubleVar(Variable):
    _default = 0.0

    def _coerce(self, value):
        if value is None or value == "":
            return 0.0
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0


class BooleanVar(Variable):
    _default = False

    def _coerce(self, value):
        if isinstance(value, str):
            return value.strip().lower() not in ("", "0", "false", "no", "off", "n", "f")
        return bool(value)
