"""几何管理器：在 Qt 上模拟 Tkinter 的 pack / grid / place 写法。"""

from __future__ import annotations

from PyQt5.QtCore import QEvent, QObject, QRect, QSize, Qt
from PyQt5.QtWidgets import QGridLayout, QLayout, QLayoutItem, QVBoxLayout, QWidget, QWidgetItem
from PyQt5 import sip

_VALID_SIDES = ("top", "bottom", "left", "right")
_VALID_FILLS = ("none", "x", "y", "both")
_VALID_ANCHORS = ("center", "n", "s", "e", "w", "ne", "nw", "se", "sw")


def _pair(value, default=0):
    """把 Tk 风格的 padx / pady（整数或二元组）统一成 (a, b)。"""
    if value is None:
        return (default, default)
    if isinstance(value, (tuple, list)):
        if len(value) == 0:
            return (default, default)
        if len(value) == 1:
            v = int(value[0])
            return (v, v)
        return (int(value[0]), int(value[1]))
    v = int(value)
    return (v, v)


def _norm_side(value):
    s = str(value).lower()
    if s not in _VALID_SIDES:
        raise ValueError(f"side 只能是 {_VALID_SIDES} 之一，收到: {value!r}")
    return s


def _norm_fill(value):
    if isinstance(value, bool):
        return "both" if value else "none"
    s = str(value).lower()
    if s in ("", "none", "false", "0"):
        return "none"
    if s in ("both", "xy", "yx", "true", "1"):
        return "both"
    if s in _VALID_FILLS:
        return s
    raise ValueError(f"fill 只能是 'none' / 'x' / 'y' / 'both'，收到: {value!r}")


def _norm_anchor(value):
    s = str(value).lower()
    if s not in _VALID_ANCHORS:
        raise ValueError(f"anchor 只能是 {_VALID_ANCHORS} 之一，收到: {value!r}")
    return s


def _get_padding(container):
    pad = getattr(container, "_ewui_padding", None)
    if pad is None:
        return (0, 0, 0, 0)
    return pad


def _apply_padding(layout, container):
    """把容器的内边距设置到布局上。padding 存储顺序为 (左, 右, 上, 下)。"""
    left, right, top, bottom = _get_padding(container)
    layout.setContentsMargins(int(left), int(top), int(right), int(bottom))


class _PackEntry:
    __slots__ = ("item", "side", "fill", "expand", "padx", "pady", "ipadx", "ipady", "anchor")

    def __init__(self, item: QLayoutItem, side="top", fill="none", expand=False,
                 padx=(0, 0), pady=(0, 0), ipadx=0, ipady=0, anchor="center"):
        self.item = item
        self.side = side
        self.fill = fill
        self.expand = bool(expand)
        self.padx = padx
        self.pady = pady
        self.ipadx = int(ipadx)
        self.ipady = int(ipady)
        self.anchor = anchor

    def update(self, side="top", fill="none", expand=False,
               padx=(0, 0), pady=(0, 0), ipadx=0, ipady=0, anchor="center"):
        self.side = side
        self.fill = fill
        self.expand = bool(expand)
        self.padx = padx
        self.pady = pady
        self.ipadx = int(ipadx)
        self.ipady = int(ipady)
        self.anchor = anchor


class PackLayout(QLayout):
    """仿 Tkinter pack 的简单流式布局。

    按添加顺序依次从容器空腔的指定 side（top/bottom/left/right）切走一块区域，
    支持 fill、expand、padx/pady、ipadx/ipady、anchor。
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items: list[_PackEntry] = []
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(0)

    # ---- 必要的 QLayout 虚函数 ----
    def addItem(self, item: QLayoutItem):
        self._items.append(_PackEntry(item))
        self.invalidate()

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        if 0 <= index < len(self._items):
            return self._items[index].item
        return None

    def takeAt(self, index):
        if 0 <= index < len(self._items):
            entry = self._items.pop(index)
            self.invalidate()
            return entry.item
        return None

    def expandingDirections(self):
        if any(e.expand for e in self._items):
            return Qt.Horizontal | Qt.Vertical
        return Qt.Orientations()

    def hasHeightForWidth(self):
        return False

    # ---- 自己的接口 ----
    def addWidget(self, widget: QWidget, **options):
        opts = self._normalize(options)
        for entry in self._items:
            if entry.item.widget() is widget:
                entry.update(**opts)
                self.invalidate()
                return entry
        entry = _PackEntry(QWidgetItem(widget), **opts)
        self._items.append(entry)
        self.invalidate()
        return entry

    def removeWidget(self, widget: QWidget):
        for i, entry in enumerate(self._items):
            if entry.item.widget() is widget:
                self.takeAt(i)
                return True
        return False

    def _normalize(self, options):
        unknown = set(options) - {"side", "fill", "expand", "padx", "pady", "ipadx", "ipady", "anchor"}
        if unknown:
            raise TypeError(f"pack() 不支持参数: {', '.join(sorted(unknown))}")
        return {
            "side": _norm_side(options.get("side", "top")),
            "fill": _norm_fill(options.get("fill", "none")),
            "expand": bool(options.get("expand", False)),
            "padx": _pair(options.get("padx")),
            "pady": _pair(options.get("pady")),
            "ipadx": int(options.get("ipadx", 0) or 0),
            "ipady": int(options.get("ipady", 0) or 0),
            "anchor": _norm_anchor(options.get("anchor", "center")),
        }

    def _hint(self, entry: _PackEntry, avail_width=None):
        hint = entry.item.sizeHint().expandedTo(entry.item.minimumSize())
        if avail_width is not None and entry.item.hasHeightForWidth():
            hfw = entry.item.heightForWidth(max(0, avail_width))
            if hfw > hint.height():
                hint = QSize(hint.width(), hfw)
        return hint

    def sizeHint(self):
        vertical_h = 0
        horizontal_w = 0
        vertical_w = 0
        horizontal_h = 0
        for entry in self._items:
            hint = self._hint(entry)
            if entry.side in ("top", "bottom"):
                vertical_h += hint.height() + entry.pady[0] + entry.pady[1] + entry.ipady
                vertical_w = max(vertical_w, hint.width() + entry.padx[0] + entry.padx[1] + entry.ipadx)
            else:
                horizontal_w += hint.width() + entry.padx[0] + entry.padx[1] + entry.ipadx
                horizontal_h = max(horizontal_h, hint.height() + entry.pady[0] + entry.pady[1] + entry.ipady)
        m = self.contentsMargins()
        return QSize(vertical_w + horizontal_w + m.left() + m.right(),
                     vertical_h + horizontal_h + m.top() + m.bottom())

    def minimumSize(self):
        return QSize(0, 0)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        items = self._items
        if not items:
            return
        m = self.contentsMargins()
        inner = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        if inner.width() < 0:
            inner.setWidth(0)
        if inner.height() < 0:
            inner.setHeight(0)

        hints = []
        for entry in items:
            avail = None
            if entry.side in ("top", "bottom"):
                avail = inner.width() - entry.padx[0] - entry.padx[1] - entry.ipadx
            else:
                avail = inner.height() - entry.pady[0] - entry.pady[1] - entry.ipady
            hints.append(self._hint(entry, avail))

        # 第一遍：按基础尺寸模拟切分，计算剩余空间
        # 带 expand 的控件只占用最小尺寸作为基础，把多余空间全部留出来再分配，
        # 这样后面的控件（例如底部状态栏）不会被挤出容器外。
        base = [0] * len(items)
        cavity = QRect(inner)
        for i, entry in enumerate(items):
            hint = hints[i]
            if entry.side in ("top", "bottom"):
                if entry.expand:
                    min_h = entry.item.minimumSize().height()
                    want = min_h + entry.pady[0] + entry.pady[1] + entry.ipady
                else:
                    want = hint.height() + entry.pady[0] + entry.pady[1] + entry.ipady
                size = min(want, max(0, cavity.height()))
                base[i] = size
                if entry.side == "top":
                    cavity.setTop(cavity.top() + size)
                else:
                    cavity.setBottom(cavity.bottom() - size)
            else:
                if entry.expand:
                    min_w = entry.item.minimumSize().width()
                    want = min_w + entry.padx[0] + entry.padx[1] + entry.ipadx
                else:
                    want = hint.width() + entry.padx[0] + entry.padx[1] + entry.ipadx
                size = min(want, max(0, cavity.width()))
                base[i] = size
                if entry.side == "left":
                    cavity.setLeft(cavity.left() + size)
                else:
                    cavity.setRight(cavity.right() - size)
        leftover_w = max(0, cavity.width())
        leftover_h = max(0, cavity.height())

        # 分配 expand 额外空间
        extra = [0] * len(items)
        exp_v = [i for i, e in enumerate(items) if e.expand and e.side in ("top", "bottom")]
        exp_h = [i for i, e in enumerate(items) if e.expand and e.side in ("left", "right")]
        if exp_v:
            share = leftover_h // len(exp_v)
            rem = leftover_h - share * len(exp_v)
            for i in exp_v:
                extra[i] = share + (1 if rem > 0 else 0)
                if rem > 0:
                    rem -= 1
        if exp_h:
            share = leftover_w // len(exp_h)
            rem = leftover_w - share * len(exp_h)
            for i in exp_h:
                extra[i] = share + (1 if rem > 0 else 0)
                if rem > 0:
                    rem -= 1

        # 第二遍：真正摆放
        cavity = QRect(inner)
        for i, entry in enumerate(items):
            hint = hints[i]
            size = base[i] + extra[i]
            if entry.side in ("top", "bottom"):
                width = max(0, cavity.width())
                if entry.side == "top":
                    y = cavity.top()
                    cavity.setTop(cavity.top() + size)
                else:
                    y = cavity.bottom() - size + 1
                    cavity.setBottom(cavity.bottom() - size)
                parcel = QRect(cavity.left(), y, width, size)
            else:
                height = max(0, cavity.height())
                if entry.side == "left":
                    x = cavity.left()
                    cavity.setLeft(cavity.left() + size)
                else:
                    x = cavity.right() - size + 1
                    cavity.setRight(cavity.right() - size)
                parcel = QRect(x, cavity.top(), size, height)

            padl, padr = entry.padx
            padt, padb = entry.pady
            area = parcel.adjusted(padl, padt, -padr, -padb)
            aw = max(0, area.width())
            ah = max(0, area.height())

            ww = aw if entry.fill in ("x", "both") else min(hint.width(), aw)
            hh = ah if entry.fill in ("y", "both") else min(hint.height(), ah)

            if entry.anchor == "center":
                hx, vy = "c", "c"
            else:
                hx = "w" if "w" in entry.anchor else ("e" if "e" in entry.anchor else "c")
                vy = "n" if "n" in entry.anchor else ("s" if "s" in entry.anchor else "c")

            if hx == "w":
                x = area.left()
            elif hx == "e":
                x = area.left() + aw - ww
            else:
                x = area.left() + (aw - ww) // 2

            if vy == "n":
                y = area.top()
            elif vy == "s":
                y = area.top() + ah - hh
            else:
                y = area.top() + (ah - hh) // 2

            entry.item.setGeometry(QRect(x, y, ww, hh))


# ---------------------------------------------------------------------------
# 对外接口：由 Widget.pack() / grid() / place() 调用
# ---------------------------------------------------------------------------

def pack_widget(child, **options):
    host = child._host
    widget = child._qwidget
    manager = getattr(host, "_ewui_manager", None)
    if manager == "grid":
        raise RuntimeError("同一个容器中不能同时混用 pack 和 grid")
    layout = host.layout()
    if not isinstance(layout, PackLayout):
        if layout is not None:
            raise RuntimeError("容器已存在其他布局，无法使用 pack")
        layout = PackLayout(host)
        _apply_padding(layout, host)
        host.setLayout(layout)
        host._ewui_manager = "pack"
    if widget.parentWidget() is not host:
        widget.setParent(host)
    entry = layout.addWidget(widget, **options)
    widget.show()
    child._geometry = ("pack", host)
    child._place_info = None
    return entry


def pack_forget(child):
    host = child._host
    layout = host.layout() if host is not None else None
    if isinstance(layout, PackLayout):
        layout.removeWidget(child._qwidget)
    child._qwidget.hide()
    child._geometry = None


def grid_widget(child, **options):
    host = child._host
    widget = child._qwidget
    manager = getattr(host, "_ewui_manager", None)
    if manager == "pack":
        raise RuntimeError("同一个容器中不能同时混用 pack 和 grid")
    layout = host.layout()
    if not isinstance(layout, QGridLayout):
        if layout is not None:
            raise RuntimeError("容器已存在其他布局，无法使用 grid")
        layout = QGridLayout(host)
        layout.setSpacing(6)
        layout.setContentsMargins(0, 0, 0, 0)
        _apply_padding(layout, host)
        host.setLayout(layout)
        host._ewui_manager = "grid"
    else:
        _apply_padding(layout, host)

    allowed = {"row", "column", "sticky", "padx", "pady", "rowspan", "columnspan", "ipadx", "ipady"}
    unknown = set(options) - allowed
    if unknown:
        raise TypeError(f"grid() 不支持参数: {', '.join(sorted(unknown))}")
    row = int(options.get("row", 0))
    column = int(options.get("column", 0))
    rowspan = int(options.get("rowspan", 1))
    columnspan = int(options.get("columnspan", 1))
    sticky = str(options.get("sticky", "")).lower()
    padx = _pair(options.get("padx"))
    pady = _pair(options.get("pady"))

    # 如果这个控件之前已经 grid 过，先从原位置移除
    old = child._grid_info
    if old is not None:
        old_layout, old_target = old[0], old[1]
        try:
            old_layout.removeWidget(old_target)
        except Exception:
            pass

    target = widget
    if padx != (0, 0) or pady != (0, 0):
        # Qt 的单元格不支持单独 margin，用一个透明容器包一层来模拟 padx / pady
        holder = QWidget(host)
        holder_layout = QVBoxLayout(holder)
        holder_layout.setContentsMargins(padx[0], pady[0], padx[1], pady[1])
        holder_layout.setSpacing(0)
        holder_layout.addWidget(widget)
        target = holder

    if target.parentWidget() is not host:
        target.setParent(host)

    align = Qt.Alignment(0)
    # sticky 同时包含 w 和 e 表示水平拉伸（不设置对齐位）；只含一个则靠边；都不含则居中
    if "w" in sticky and "e" not in sticky:
        align |= Qt.AlignLeft
    elif "e" in sticky and "w" not in sticky:
        align |= Qt.AlignRight
    elif "w" not in sticky and "e" not in sticky:
        align |= Qt.AlignHCenter
    if "n" in sticky and "s" not in sticky:
        align |= Qt.AlignTop
    elif "s" in sticky and "n" not in sticky:
        align |= Qt.AlignBottom
    elif "n" not in sticky and "s" not in sticky:
        align |= Qt.AlignVCenter

    layout.addWidget(target, row, column, rowspan, columnspan, align)
    target.show()
    child._grid_info = (layout, target, row, column, rowspan, columnspan)
    child._geometry = ("grid", host)
    child._place_info = None


def grid_forget(child):
    info = child._grid_info
    if info is not None:
        layout, target = info[0], info[1]
        try:
            layout.removeWidget(target)
        except Exception:
            pass
        if target is not child._qwidget:
            target.hide()
        child._grid_info = None
    child._qwidget.hide()
    child._geometry = None


def grid_configure(host, index, kind="column", **options):
    layout = host.layout()
    if not isinstance(layout, QGridLayout):
        layout = QGridLayout(host)
        layout.setSpacing(6)
        layout.setContentsMargins(0, 0, 0, 0)
        _apply_padding(layout, host)
        host.setLayout(layout)
        host._ewui_manager = "grid"
    unknown = set(options) - {"weight", "minsize"}
    if unknown:
        raise TypeError(f"grid_*configure() 不支持参数: {', '.join(sorted(unknown))}")
    index = int(index)
    weight = int(options.get("weight", 0) or 0)
    minsize = int(options.get("minsize", 0) or 0)
    if kind == "column":
        layout.setColumnStretch(index, weight)
        if minsize:
            layout.setColumnMinimumWidth(index, minsize)
    else:
        layout.setRowStretch(index, weight)
        if minsize:
            layout.setRowMinimumHeight(index, minsize)


# ---- place ----

class _PlaceManager(QObject):
    """监听容器大小变化，重新摆放使用 place() 的子控件。"""

    def __init__(self, host):
        super().__init__(host)
        self._host = host

    def eventFilter(self, obj, event):
        try:
            if obj is self._host and event.type() in (QEvent.Resize, QEvent.Show):
                _reposition_place(self._host)
        except Exception:
            import traceback
            traceback.print_exc()
        return False


def _reposition_place(host):
    wrappers = getattr(host, "_ewui_place_children", None)
    if not wrappers:
        return
    host_w = host.width()
    host_h = host.height()
    for child in list(wrappers):
        try:
            if sip.isdeleted(child._qwidget):
                continue
            _place_one(child, host_w, host_h)
        except RuntimeError:
            continue


def _place_one(child, host_w=None, host_h=None):
    host = child._host
    widget = child._qwidget
    info = child._place_info
    if info is None:
        return
    if host_w is None:
        host_w = host.width()
    if host_h is None:
        host_h = host.height()

    x = float(info.get("x", 0) or 0)
    y = float(info.get("y", 0) or 0)
    relx = float(info.get("relx", 0) or 0)
    rely = float(info.get("rely", 0) or 0)
    width = info.get("width")
    height = info.get("height")
    relwidth = info.get("relwidth")
    relheight = info.get("relheight")
    anchor = str(info.get("anchor", "nw")).lower()

    px = x + relx * host_w
    py = y + rely * host_h
    if relwidth is not None:
        pw = float(relwidth) * host_w
    elif width is not None:
        pw = float(width)
    else:
        pw = widget.sizeHint().width()
    if relheight is not None:
        ph = float(relheight) * host_h
    elif height is not None:
        ph = float(height)
    else:
        ph = widget.sizeHint().height()

    if anchor != "center":
        if "w" in anchor:
            pass
        elif "e" in anchor:
            px -= pw
        else:
            px -= pw / 2
        if "n" in anchor:
            pass
        elif "s" in anchor:
            py -= ph
        else:
            py -= ph / 2
    else:
        px -= pw / 2
        py -= ph / 2

    widget.setGeometry(int(round(px)), int(round(py)), max(0, int(round(pw))), max(0, int(round(ph))))


def place_widget(child, **options):
    host = child._host
    widget = child._qwidget
    allowed = {"x", "y", "relx", "rely", "width", "height", "relwidth", "relheight", "anchor"}
    unknown = set(options) - allowed
    if unknown:
        raise TypeError(f"place() 不支持参数: {', '.join(sorted(unknown))}")
    anchor = str(options.get("anchor", "nw")).lower()
    if anchor not in ("center", "n", "s", "e", "w", "ne", "nw", "se", "sw"):
        raise ValueError(f"place() anchor 非法: {anchor!r}")
    info = dict(options)
    info["anchor"] = anchor
    child._place_info = info
    if widget.parentWidget() is not host:
        widget.setParent(host)
    if getattr(host, "_ewui_place_manager", None) is None:
        manager = _PlaceManager(host)
        host.installEventFilter(manager)
        host._ewui_place_manager = manager
    children = getattr(host, "_ewui_place_children", None)
    if children is None:
        children = []
        host._ewui_place_children = children
    if child not in children:
        children.append(child)
    widget.show()
    widget.raise_()
    _place_one(child)


def place_forget(child):
    host = child._host
    children = getattr(host, "_ewui_place_children", None)
    if children and child in children:
        children.remove(child)
    child._place_info = None
    child._qwidget.hide()
