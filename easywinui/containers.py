"""容器控件：Frame / Card / ScrollFrame / Notebook（标签页）。"""

from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QVBoxLayout, QWidget

import qfluentwidgets as q

from . import layout as _layout
from .base import (
    Event,
    Widget,
    _accepts_arg,
    update_container_padding,
    resolve_host,
    to_icon,
)
from .widgets import _invoke_command


class Frame(Widget):
    """普通容器，可设置 padding / padx / pady / bg，内部子控件用 pack / grid / place 布局。"""

    def __init__(self, parent=None, padding=0, padx=None, pady=None, **options):
        host, parent_obj = resolve_host(parent)
        qw = QWidget(host)
        px = _layout._pair(padx if padx is not None else padding)
        py = _layout._pair(pady if pady is not None else padding)
        qw._ewui_padding = (px[0], px[1], py[0], py[1])
        qw._ewui_wrappers = []
        self._setup(qw, host, parent_obj, options)

    def _container(self):
        return self._qwidget

    def _set_extra(self, key, value):
        if key in ("padding", "padx", "pady"):
            update_container_padding(self._qwidget, key, value)
            return True
        return False


class Card(Widget):
    """WinUI 风格卡片容器。可带标题 / 副标题，内部子控件用 pack / grid / place 布局。"""

    def __init__(self, parent=None, title=None, subtitle=None, padding=16, elevated=False, **options):
        host, parent_obj = resolve_host(parent)
        self._padding = int(padding)
        card_cls = q.ElevatedCardWidget if elevated else q.SimpleCardWidget
        card = card_cls(host)
        outer = QVBoxLayout(card)
        outer.setContentsMargins(self._padding, self._padding, self._padding, self._padding)
        outer.setSpacing(8)
        self._outer = outer

        if title is not None:
            self._title_label = q.StrongBodyLabel(card)
            self._title_label.setText(str(title))
            outer.addWidget(self._title_label)
        else:
            self._title_label = None
        if subtitle is not None:
            self._subtitle_label = q.CaptionLabel(card)
            self._subtitle_label.setText(str(subtitle))
            outer.addWidget(self._subtitle_label)
        else:
            self._subtitle_label = None

        content = QWidget(card)
        content._ewui_wrappers = []
        content._ewui_padding = (0, 0, 0, 0)
        outer.addWidget(content, 1)
        self._content = content
        self._setup(card, host, parent_obj, options)

    def _container(self):
        return self._content

    def _set_extra(self, key, value):
        if key == "padding":
            self._padding = int(value)
            self._outer.setContentsMargins(self._padding, self._padding, self._padding, self._padding)
            return True
        if key == "title" and self._title_label is not None:
            self._title_label.setText(str(value))
            return True
        if key == "subtitle" and self._subtitle_label is not None:
            self._subtitle_label.setText(str(value))
            return True
        return False


class ScrollFrame(Widget):
    """自带滚动条的容器，内容超出高度时可滚动。内部子控件用 pack / grid / place 布局。"""

    def __init__(self, parent=None, padding=0, padx=None, pady=None, bar="auto",
                 smooth=True, **options):
        host, parent_obj = resolve_host(parent)
        sa_cls = q.SmoothScrollArea if smooth else q.ScrollArea
        sa = sa_cls(host)
        sa.setWidgetResizable(True)
        if hasattr(sa, "enableTransparentBackground"):
            try:
                sa.enableTransparentBackground()
            except Exception:
                pass
        bar_mode = str(bar).lower()
        if bar_mode == "hidden":
            sa.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        elif bar_mode == "always":
            sa.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
            sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        else:
            sa.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content = QWidget()
        content._ewui_wrappers = []
        px = _layout._pair(padx if padx is not None else padding)
        py = _layout._pair(pady if pady is not None else padding)
        content._ewui_padding = (px[0], px[1], py[0], py[1])
        sa.setWidget(content)
        self._content = content
        self._setup(sa, host, parent_obj, options)

    def _container(self):
        return self._content

    def _set_extra(self, key, value):
        if key in ("padding", "padx", "pady"):
            update_container_padding(self._content, key, value)
            return True
        return False

    def scroll_to_top(self):
        sa = self._qwidget
        if hasattr(sa, "verticalScrollBar"):
            sa.verticalScrollBar().setValue(0)

    def scroll_to_bottom(self):
        sa = self._qwidget
        if hasattr(sa, "verticalScrollBar"):
            bar = sa.verticalScrollBar()
            bar.setValue(bar.maximum())


class Notebook(Widget):
    """标签页容器（仿 ttk.Notebook）。

    用法一（Tkinter 风格）：
        nb = ui.Notebook(app)
        page = ui.Frame(nb)
        nb.add(page, text="首页")

    用法二（便捷写法）：
        nb = ui.Notebook(app)
        page = nb.add_tab("首页")
    """

    _manual_virtuals = frozenset({"<<TabClosed>>", "<<TabAdd>>"})

    def __init__(self, parent=None, command=None, closable=False, addable=False,
                 movable=False, **options):
        host, parent_obj = resolve_host(parent)
        tw = q.TabWidget(host)
        self._page_wrappers = {}
        self._command = command
        self._command_accepts = _accepts_arg(command) if command is not None else False
        self._silent = False
        self._close_handler = None
        self._setup(tw, host, parent_obj, options)
        tw.setTabsClosable(bool(closable))
        if movable:
            tw.setMovable(True)
        tw.tabBar.setAddButtonVisible(bool(addable))
        tw.currentChanged.connect(self._on_current_changed)
        tw.tabCloseRequested.connect(self._on_close_requested)
        tw.tabAddRequested.connect(self._on_add_requested)

    def _container(self):
        return self._qwidget

    # ---- 添加 / 移除页面 ----
    def add_tab(self, text="", icon=None, page=None):
        """新建一个页面（Frame）并添加到末尾，返回该页面容器。"""
        if page is None:
            page = Frame(self)
        self.add(page, text=text, icon=icon)
        return page

    def add(self, child, text="", icon=None):
        """Tkinter 风格：把已有的 Frame（或控件）作为一页加入，text 为标签标题。"""
        if isinstance(child, Widget):
            qwid = child._qwidget
        elif isinstance(child, QWidget):
            qwid = child
        else:
            raise TypeError("Notebook.add() 的第一个参数必须是 Frame 或控件")
        self._silent = True
        try:
            qwid.setParent(self._qwidget.stackedWidget)
            self._qwidget.addTab(qwid, str(text), to_icon(icon))
        finally:
            self._silent = False
        self._page_wrappers[qwid] = child if isinstance(child, Widget) else None

    def insert(self, pos, child, text="", icon=None):
        if isinstance(child, Widget):
            qwid = child._qwidget
        elif isinstance(child, QWidget):
            qwid = child
        else:
            raise TypeError("Notebook.insert() 的参数必须是 Frame 或控件")
        self._silent = True
        try:
            qwid.setParent(self._qwidget.stackedWidget)
            self._qwidget.insertTab(int(pos), qwid, str(text), to_icon(icon))
        finally:
            self._silent = False
        self._page_wrappers[qwid] = child if isinstance(child, Widget) else None

    def forget(self, tab):
        """移除标签页，但页面控件本身仍然保留。"""
        idx = self._resolve(tab)
        qwid = self._qwidget.stackedWidget.widget(idx)
        self._page_wrappers.pop(qwid, None)
        self._qwidget.removeTab(idx)

    def clear(self):
        self._page_wrappers.clear()
        self._qwidget.clear()

    # ---- 索引 / 当前页 ----
    def _resolve(self, tab):
        if tab is None or (isinstance(tab, str) and tab == "current"):
            return self._qwidget.currentIndex()
        if isinstance(tab, bool):
            raise TypeError("标签页索引不能是 bool")
        if isinstance(tab, int):
            count = self._qwidget.count()
            if tab < 0 or tab >= count:
                raise IndexError(f"标签页索引越界: {tab}（共 {count} 页）")
            return tab
        if isinstance(tab, Widget):
            qwid = tab._qwidget
        elif isinstance(tab, QWidget):
            qwid = tab
        else:
            qwid = None
        if qwid is not None:
            idx = self._qwidget.stackedWidget.indexOf(qwid)
            if idx < 0:
                raise ValueError("该页面不在当前 Notebook 中")
            return idx
        if isinstance(tab, str):
            for i in range(self._qwidget.count()):
                if self._qwidget.tabText(i) == tab:
                    return i
            raise ValueError(f"找不到标题为 {tab!r} 的标签页")
        raise TypeError(f"无法识别的标签页参数: {tab!r}")

    def select(self, tab=None):
        """不传参数返回当前页索引；传入页面/索引/标题则切换到该页。"""
        if tab is None:
            return self._qwidget.currentIndex()
        idx = self._resolve(tab)
        old = self._qwidget.currentIndex()
        self._qwidget.setCurrentIndex(idx)
        if idx != old:
            # TabWidget 只有点击时才会发 currentChanged，程序切换需要手动触发回调
            self._on_current_changed(idx)
        return None

    def current(self):
        return self._qwidget.currentIndex()

    current_tab = current

    def current_page(self):
        wrapper = self._page_wrappers.get(self._qwidget.currentWidget())
        return wrapper if wrapper is not None else self._qwidget.currentWidget()

    def tabs(self):
        sw = self._qwidget.stackedWidget
        result = []
        for i in range(sw.count()):
            qwid = sw.widget(i)
            wrapper = self._page_wrappers.get(qwid)
            result.append(wrapper if wrapper is not None else qwid)
        return result

    def count(self):
        return self._qwidget.count()

    # ---- 标签页属性 ----
    def index(self, tab="current"):
        if isinstance(tab, str) and tab == "end":
            return self._qwidget.count() - 1
        return self._resolve(tab)

    def tab(self, tab, option=None, **options):
        idx = self._resolve(tab)
        tw = self._qwidget
        if not options:
            if option is None:
                return {
                    "text": tw.tabText(idx),
                    "state": "normal" if tw.isTabEnabled(idx) else "disabled",
                }
            return self._get_tab_option(idx, option)
        for key, value in options.items():
            self._set_tab_option(idx, key, value)

    def _set_tab_option(self, idx, key, value):
        tw = self._qwidget
        if key == "text":
            tw.setTabText(idx, str(value))
        elif key == "state":
            tw.setTabEnabled(idx, str(value).lower() not in ("disabled", "hidden"))
            if str(value).lower() == "hidden":
                tw.setTabVisible(idx, False)
        elif key == "icon":
            tw.setTabIcon(idx, to_icon(value))
        else:
            raise TypeError(f"标签页不支持选项 {key!r}")

    def _get_tab_option(self, idx, option):
        tw = self._qwidget
        if option == "text":
            return tw.tabText(idx)
        if option == "state":
            return "normal" if tw.isTabEnabled(idx) else "disabled"
        raise KeyError(f"标签页没有选项 {option!r}")

    def hide(self, tab):
        idx = self._resolve(tab)
        self._qwidget.setTabVisible(idx, False)

    def enable_tab(self, tab):
        idx = self._resolve(tab)
        self._qwidget.setTabEnabled(idx, True)

    def disable_tab(self, tab):
        idx = self._resolve(tab)
        self._qwidget.setTabEnabled(idx, False)

    def set_tabs_closable(self, closable=True):
        self._qwidget.setTabsClosable(bool(closable))

    def set_addable(self, addable=True):
        self._qwidget.tabBar.setAddButtonVisible(bool(addable))

    def on_tab_close(self, callback):
        """设置关闭标签前的回调：callback(page) 返回 False 时阻止关闭。"""
        self._close_handler = callback

    # ---- 内部信号 ----
    def _on_current_changed(self, index):
        if self._silent:
            return
        _invoke_command(self, self._command, self._command_accepts,
                        type="tabchange", index=index, value=index)

    def _fire_manual(self, seq, event):
        for binding in list(self._bindings):
            if binding["seq"] != seq or binding["kind"] != "manual":
                continue
            try:
                if binding["accepts"]:
                    binding["cb"](event)
                else:
                    binding["cb"]()
            except Exception:
                import traceback
                traceback.print_exc()

    def _on_close_requested(self, index):
        tw = self._qwidget
        if index < 0 or index >= tw.count():
            return
        qwid = tw.stackedWidget.widget(index)
        page = self._page_wrappers.get(qwid)
        if page is None:
            page = qwid
        text = tw.tabText(index)
        allowed = True
        if self._close_handler is not None:
            result = self._close_handler(page) if _accepts_arg(self._close_handler) else self._close_handler()
            if result is False:
                allowed = False
        if not allowed:
            return
        self._page_wrappers.pop(qwid, None)
        tw.removeTab(index)
        event = Event(widget=self, type="<<TabClosed>>", index=index, value=page, page=page, text=text)
        self._fire_manual("<<TabClosed>>", event)

    def _on_add_requested(self):
        event = Event(widget=self, type="<<TabAdd>>")
        self._fire_manual("<<TabAdd>>", event)


Tabs = Notebook
TabView = Notebook
ScrollableFrame = ScrollFrame
ScrolledFrame = ScrollFrame
