"""EasyWinUI：用类似 Tkinter 的语法快速编写 WinUI / Fluent 风格界面。

基于 PyQt5 + PyQt-Fluent-Widgets，所有控件与布局写法尽量贴近 Tkinter：

    import easywinui as ui

    app = ui.App(title="你好，WinUI", width=900, height=600, theme="dark")

    label = ui.Label(app, "欢迎使用 EasyWinUI", style="title")
    label.pack(pady=20)

    button = ui.Button(app, "点我", primary=True,
                       command=lambda: label.configure(text="按钮被点击了！"))
    button.pack()

    tabs = ui.Notebook(app)
    tabs.pack(fill="both", expand=True, padx=12, pady=12)
    page1 = tabs.add_tab("第一页")
    ui.Label(page1, "这是第一页").pack(pady=20)
    tabs.add_tab("第二页")

    app.mainloop()

主要内容：
- 初始化：ui.App(title=..., width=..., height=..., theme="light"|"dark"|"auto", mica=True)
- 容器：Frame / Card / ScrollFrame / Notebook（标签页，支持 tabs.add(page, text=...) 与 tabs.add_tab("标题")）
- 控件：Label / Button / Entry / Text / Checkbutton / Radiobutton / Switch / Combobox /
        Spinbox / DoubleSpinbox / Scale(Slider) / Progressbar / ProgressRing / Listbox / Separator / Image
- 布局：pack / grid / place，对应 Tkinter 参数（side / fill / expand / padx / pady / row / column / sticky ...）
- 变量：StringVar / IntVar / DoubleVar / BooleanVar（支持 textvariable、variable、trace_add）
- 事件：command=...、bind("<Button-1>", fn)、bind("<<ComboboxSelected>>", fn)、bind("<<NotebookTabChanged>>", fn)
- 其他：config / configure / cget、app.geometry("900x600+100+80")、app.title()、app.protocol(...)、
        app.after(...)、ui.info / ui.showinfo / ui.askyesno 等消息框
"""

from __future__ import annotations

# 屏蔽 qfluentwidgets 导入时在控制台打印的广告提示
import contextlib as _contextlib
import io as _io

with _contextlib.redirect_stdout(_io.StringIO()):
    import qfluentwidgets as _qfluentwidgets  # noqa: F401

from .app import (
    App,
    ask,
    askokcancel,
    askyesno,
    confirm,
    error,
    get_theme,
    info,
    mainloop,
    set_theme,
    set_theme_color,
    setTheme,
    setThemeColor,
    showinfo,
    showerror,
    showwarning,
    warn,
    warning,
)
from .base import (
    Event,
    Widget,
    after_cancel,
    get_default_root,
)
from .containers import (
    Card,
    Frame,
    Notebook,
    ScrollableFrame,
    ScrollFrame,
    ScrolledFrame,
    TabView,
    Tabs,
)
from .variables import (
    BooleanVar,
    DoubleVar,
    IntVar,
    StringVar,
    Variable,
)
from .widgets import (
    Button,
    Checkbutton,
    Combobox,
    DoubleSpinbox,
    Entry,
    Image,
    Label,
    Listbox,
    Progressbar,
    ProgressRing,
    Radiobutton,
    Scale,
    Separator,
    Slider,
    Spinbox,
    Switch,
    Text,
)

# 与 tkinter.Tk / Tkinter 包名习惯对齐的别名
Tk = App
Window = App
Toplevel = App

__version__ = "0.1.0"

__all__ = [
    "App", "Window", "Tk", "Toplevel", "mainloop",
    "Frame", "Card", "ScrollFrame", "ScrollableFrame", "ScrolledFrame",
    "Notebook", "Tabs", "TabView",
    "Label", "Button", "Entry", "Text",
    "Checkbutton", "Radiobutton", "Switch",
    "Combobox", "Spinbox", "DoubleSpinbox",
    "Scale", "Slider", "Progressbar", "ProgressRing",
    "Listbox", "Separator", "Image",
    "Variable", "StringVar", "IntVar", "DoubleVar", "BooleanVar",
    "Event", "Widget", "after_cancel", "get_default_root",
    "set_theme", "get_theme", "set_theme_color", "setTheme", "setThemeColor",
    "showinfo", "showwarning", "showerror", "askyesno", "askokcancel",
    "info", "warn", "warning", "error", "ask", "confirm",
    "__version__",
]
