# EasyWinUI

用类似 **Tkinter** 的语法快速编写 **WinUI / Fluent** 风格的 Python 桌面界面。

EasyWinUI 基于 **PyQt5 + PyQt-Fluent-Widgets** 封装，把原本繁琐的 Qt / Fluent 写法收敛成 `Label`、`Button`、`Entry`、`Notebook` 等熟悉的 Tkinter 风格接口，同时保留原生 WinUI 风格的标题栏、Mica 背景与 Fluent 控件外观。

> 本项目使用 Trae 编写。

## 特性

- **Tkinter 风格 API**：`app = ui.App(...)`、`widget.pack()`、`widget.grid()`、`widget.place()`、`widget.config(...)`、`var = ui.StringVar()`、`command=`、`bind(...)`
- **WinUI / Fluent 外观**：Fluent 标题栏、Mica 背景、圆角卡片、强调色按钮、Windows 11 风格开关与滑块
- **完整常用控件**：标签、按钮、输入框、多行文本、复选框、单选框、开关、下拉框、数字微调框、滑块、进度条、环形进度、列表框、分隔线、图片
- **容器与标签页**：`Frame`、`Card`、`ScrollFrame`、`Notebook`（支持 `tabs.add(page, text=...)` 和 `tabs.add_tab("标题")` 两种写法）
- **双向变量绑定**：`StringVar` / `IntVar` / `DoubleVar` / `BooleanVar`，支持 `textvariable`、`variable`、`trace_add`
- **主题切换**：浅色 / 深色 / 跟随系统，支持自定义强调色
- **消息弹窗**：Fluent 风格的 `ui.info`、`ui.warn`、`ui.error`、`ui.askyesno`

## 安装

需要 Python 3.9+ 以及 PyQt5、PyQt-Fluent-Widgets：

```powershell
pip install PyQt5 PyQt-Fluent-Widgets
```

在项目目录中安装本库（可选，方便其它项目导入）：

```powershell
pip install -e .
```

## 快速开始

```python
import easywinui as ui

# 1. 初始化窗口（不再需要选择后端，默认使用 PyQt-Fluent）
app = ui.App(title="演示", width=900, height=600, theme="dark")

# 2. 创建控件
label = ui.Label(app, "你好，WinUI!", style="title")
label.pack(pady=20)

entry = ui.Entry(app, placeholder="输入点什么")
entry.pack(padx=20, fill="x")

def on_click():
    who = entry.get().strip() or "世界"
    ui.info("提示", f"你好，{who}！")

button = ui.Button(app, "显示内容", primary=True, command=on_click)
button.pack(pady=10)

# 3. 标签页
tabs = ui.Notebook(app)
tabs.pack(fill="both", expand=True, padx=20, pady=10)

# 写法一：Tkinter 风格
page1 = ui.Frame(tabs)
tabs.add(page1, text="第一页")
ui.Label(page1, "这是第一页").pack(pady=20)

# 写法二：便捷写法
page2 = tabs.add_tab("第二页", icon="setting")
ui.Label(page2, "这是第二页").pack(pady=20)

# 4. 进入事件循环
app.mainloop()
```

## 控件一览

| 控件 | 说明 |
| --- | --- |
| `Label` | 文本标签，`style` 可选 `body` / `strong` / `caption` / `subtitle` / `title` / `large` / `display` |
| `Button` | 按钮，`style` 可选 `default` / `primary` / `subtle` / `pill` / `link`，支持 `icon="home"` 这类 FluentIcon 名称 |
| `Entry` | 单行输入框，支持 `placeholder`、`show="*"` 密码模式、`textvariable` |
| `Text` | 多行文本框，支持 `get` / `insert` / `delete`，索引如 `"end"`、`"1.0"` |
| `Checkbutton` | 复选框，支持 `variable`、`onvalue` / `offvalue`、`command` |
| `Radiobutton` | 单选框，多个单选共享同一个 `variable` 即可分组 |
| `Switch` | WinUI 风格开关，接口同 `Checkbutton` |
| `Combobox` | 下拉选择框，支持 `values`、`textvariable`，`editable=True` 可输入 |
| `Spinbox` / `DoubleSpinbox` | 整数 / 浮点微调框，支持 `from_`、`to`、`increment` |
| `Scale` / `Slider` | 滑块，支持 `from_`、`to`、`variable` |
| `Progressbar` | 进度条，`mode="determinate"` / `"indeterminate"` |
| `ProgressRing` | 圆环加载指示器 |
| `Listbox` | 列表框，支持 `insert` / `delete` / `get` / `curselection` |
| `Separator` | 分隔线，`orient="horizontal"` / `"vertical"` |
| `Image` | 图片，支持缩放与保持比例 |

## 容器与布局

```python
frame = ui.Frame(app, padding=16, bg="#ffffff")
frame.pack(fill="both", expand=True, padx=16, pady=16)

ui.Label(frame, "用户名").grid(row=0, column=0, sticky="w", padx=(0, 12), pady=6)
ui.Entry(frame).grid(row=0, column=1, sticky="we", pady=6)
frame.grid_columnconfigure(1, weight=1)
```

- `pack(side="top"|"bottom"|"left"|"right", fill="x"|"y"|"both", expand=True, padx=..., pady=..., anchor=...)`
- `grid(row=0, column=0, sticky="nsew", rowspan=..., columnspan=..., padx=..., pady=...)`
- `place(x=..., y=..., relx=..., rely=..., width=..., height=..., anchor=...)`

其它容器：

```python
card = ui.Card(app, title="卡片标题", subtitle="副标题", padding=16)
scroll = ui.ScrollFrame(app, padding=16)
```

## 变量绑定

```python
name = ui.StringVar(value="")
ui.Entry(app, textvariable=name).pack()
ui.Label(app, textvariable=name).pack()

agreed = ui.BooleanVar(value=False)
ui.Checkbutton(app, "已同意", variable=agreed).pack()

name.trace_add("write", lambda var: print("输入变化:", var.get()))
```

## 标签页

```python
tabs = ui.Notebook(app)
tabs.pack(fill="both", expand=True)

page1 = ui.Frame(tabs)
tabs.add(page1, text="首页")
page2 = tabs.add_tab("设置", icon="setting")

tabs.select(page2)          # 切换到指定页
tabs.tab(0, text="新标题")  # 修改标签标题
print(tabs.current())       # 当前页索引
```

可关闭 / 可新增标签页：

```python
tabs = ui.Notebook(app, closable=True, addable=True)
tabs.on_tab_close(lambda page: True)               # 返回 False 可阻止关闭
tabs.bind("<<TabClosed>>", lambda e: print("关闭了", e.index))
tabs.bind("<<TabAdd>>", lambda e: tabs.add_tab("新标签"))
```

## 事件与回调

```python
button = ui.Button(app, "点我", command=lambda: label.config(text="已点击"))
button.bind("<<Click>>", lambda e: print("点击"))

entry = ui.Entry(app, placeholder="回车触发")
entry.bind("<Return>", lambda e: print("按下回车:", entry.get()))
entry.bind("<KeyPress>", lambda e: print("按键:", e.keysym))

combo = ui.Combobox(app, values=["A", "B"], command=lambda e: print(e.index, e.value))
combo.bind("<<ComboboxSelected>>", lambda e: print("选择了", combo.get()))
```

## 主题与窗口

```python
app = ui.App(title="我的应用", width=900, height=600, theme="dark", mica=True)
app.theme("light")              # 切换主题：light / dark / auto
ui.set_theme_color("#0078d4")   # 自定义强调色

app.title("新标题")             # 修改标题
app.geometry("900x600+100+80")  # 设置位置与大小
app.attributes("-topmost", True)
app.protocol("WM_DELETE_WINDOW", lambda: True)  # 返回 False 可阻止关闭
```

消息弹窗：

```python
ui.info("提示", "操作完成")
if ui.askyesno("确认", "确定要删除吗？"):
    ...
```

## 运行示例

```powershell
python examples/demo.py
```

示例包含三个标签页：基础控件、卡片与列表、网格与滚动。

## 目录结构

```text
EasyWinUIForPy/
├─ easywinui/
│  ├─ __init__.py     对外导出与用法说明
│  ├─ app.py          App 窗口、主题、消息弹窗
│  ├─ base.py         控件基类、事件、通用选项
│  ├─ layout.py       pack / grid / place 布局引擎
│  ├─ widgets.py      各类基础控件
│  ├─ containers.py   Frame / Card / ScrollFrame / Notebook
│  └─ variables.py    StringVar / IntVar / DoubleVar / BooleanVar
├─ examples/
│  └─ demo.py         功能演示
├─ pyproject.toml
└─ README.md
```

## 许可证

MIT
