"""EasyWinUI 功能演示：Tkinter 风格的写法，WinUI 风格的界面。

运行:
    python examples/demo.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import easywinui as ui


def main():
    app = ui.App(title="EasyWinUI 示例", width=980, height=700, theme="dark")

    # 状态变量：任何绑定到它的控件都会自动更新
    status = ui.StringVar(value="就绪")
    name_var = ui.StringVar(value="")
    agreed = ui.BooleanVar(value=False)
    level = ui.IntVar(value=1)

    # ---- 顶部标题区 ----
    header = ui.Frame(app, padx=24, pady=(16, 8))
    header.pack(fill="x")
    ui.Label(header, "EasyWinUI", style="title").pack(anchor="w")
    ui.Label(header, "像写 Tkinter 一样简单，界面却是 WinUI Fluent 风格",
             style="caption", fg="#9a9a9a").pack(anchor="w", pady=(4, 0))

    # ---- 标签页 ----
    tabs = ui.Notebook(app, command=lambda e: status.set(f"切换到第 {e.index + 1} 页"))
    tabs.pack(fill="both", expand=True, padx=24, pady=12)

    # ================= 第 1 页：基础控件 =================
    page1 = tabs.add_tab("基础控件", icon="home")

    top_row = ui.Frame(page1, padx=16, pady=8)
    top_row.pack(fill="x")

    ui.Label(top_row, "输入昵称:").pack(side="left", padx=(0, 8))
    ui.Entry(top_row, textvariable=name_var, placeholder="在这里输入...", width=240).pack(side="left")
    ui.Label(top_row, textvariable=name_var, style="strong", fg="#4cc2ff").pack(side="left", padx=12)

    buttons = ui.Frame(page1, padx=16, pady=4)
    buttons.pack(fill="x")

    def on_hello():
        who = name_var.get().strip() or "世界"
        status.set(f"你好，{who}！")

    ui.Button(buttons, "打个招呼", primary=True, icon="play", command=on_hello).pack(side="left", padx=(0, 8))
    ui.Button(buttons, "清空输入", command=lambda: name_var.set("")).pack(side="left", padx=(0, 8))
    ui.Button(buttons, "弹出对话框", style="subtle",
              command=lambda: ui.info("提示", "这是 Fluent 风格的消息框")).pack(side="left")

    # 开关 / 单选 / 复选
    switches = ui.Frame(page1, padx=16, pady=4)
    switches.pack(fill="x")
    ui.Checkbutton(switches, "已阅读并同意", variable=agreed).pack(side="left", padx=(0, 20))
    ui.Switch(switches, "夜间模式", checked=True).pack(side="left", padx=(0, 20))
    ui.Radiobutton(switches, "简单", variable=level, value=1).pack(side="left", padx=(0, 8))
    ui.Radiobutton(switches, "普通", variable=level, value=2).pack(side="left", padx=(0, 8))
    ui.Radiobutton(switches, "困难", variable=level, value=3).pack(side="left")

    # 下拉框 + 滑块
    row = ui.Frame(page1, padx=16, pady=4)
    row.pack(fill="x")
    ui.Label(row, "主题色:").pack(side="left", padx=(0, 8))
    combo = ui.Combobox(row, values=["蓝色", "绿色", "紫色", "橙色"],
                        command=lambda e: status.set(f"当前主题色: {e.value}"))
    combo.set("蓝色")
    combo.pack(side="left", padx=(0, 20))

    ui.Label(row, "滑块:").pack(side="left", padx=(0, 8))
    slider_value = ui.IntVar(value=40)
    ui.Scale(row, from_=0, to=100, variable=slider_value, width=220).pack(side="left", padx=(0, 10))
    ui.Label(row, textvariable=slider_value, fg="#4cc2ff").pack(side="left")

    # 进度条 + 文本框
    row2 = ui.Frame(page1, padx=16, pady=4)
    row2.pack(fill="x")
    progress = ui.Progressbar(row2, maximum=100, value=40, width=260)
    progress.pack(side="left", padx=(0, 12))
    ui.Button(row2, "进度 +10", command=lambda: progress.set(min(100, progress.get() + 10))).pack(side="left", padx=(0, 8))
    ui.Button(row2, "重置", command=lambda: progress.set(0)).pack(side="left", padx=(0, 8))
    ui.Progressbar(row2, mode="indeterminate", width=120).pack(side="left")

    # 多行文本
    row3 = ui.Frame(page1, padx=16, pady=(4, 12))
    row3.pack(fill="both", expand=True)
    ui.Text(row3, placeholder="多行文本框：可以输入任意内容...", height=110).pack(fill="x")

    # ================= 第 2 页：卡片与列表 =================
    page2 = tabs.add_tab("卡片与列表", icon="setting")

    cards = ui.Frame(page2, padding=16)
    cards.pack(fill="both", expand=True)

    left_card = ui.Card(cards, title="待办事项", subtitle="点击按钮添加到列表", padding=16)
    left_card.pack(side="left", fill="both", expand=True, padx=(0, 8))

    todo_var = ui.StringVar()
    todo_box = ui.Frame(left_card)
    todo_box.pack(fill="x", pady=(0, 8))
    todo_entry = ui.Entry(todo_box, textvariable=todo_var, placeholder="输入待办内容")
    todo_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

    todo_list = ui.Listbox(left_card, height=180)

    def add_todo():
        item = todo_var.get().strip()
        if item:
            todo_list.insert("end", item)
            todo_var.set("")

    ui.Button(todo_box, "添加", primary=True, command=add_todo).pack(side="left")
    todo_entry.bind("<Return>", lambda e: add_todo())
    todo_list.pack(fill="both", expand=True)

    todo_tools = ui.Frame(left_card)
    todo_tools.pack(fill="x", pady=(8, 0))

    def remove_todo():
        sel = todo_list.curselection()
        if sel:
            todo_list.delete(sel[0])

    ui.Button(todo_tools, "删除所选", command=remove_todo).pack(side="left", padx=(0, 8))
    ui.Button(todo_tools, "清空", style="subtle", command=todo_list.clear).pack(side="left")

    right_card = ui.Card(cards, title="参数设置", subtitle="Card 容器演示", padding=16)
    right_card.pack(side="left", fill="both", expand=True, padx=(8, 0))

    ui.Label(right_card, "数值微调:", style="strong").pack(anchor="w")
    ui.Spinbox(right_card, from_=0, to=100, increment=1, value=10).pack(anchor="w", pady=(4, 12))

    ui.Label(right_card, "小数微调:", style="strong").pack(anchor="w")
    ui.DoubleSpinbox(right_card, from_=0, to=10, increment=0.1, decimals=1, value=1.5).pack(anchor="w", pady=(4, 12))

    ui.Label(right_card, "分隔线:", style="strong").pack(anchor="w")
    ui.Separator(right_card).pack(fill="x", pady=(4, 12))

    ui.Switch(right_card, "启用自动保存").pack(anchor="w", pady=(0, 12))
    ui.Label(right_card, "提示：Card 内部也可以继续使用 pack / grid / place。",
             wraplength=260, style="caption").pack(anchor="w")

    # ================= 第 3 页：网格与滚动 =================
    page3 = tabs.add_tab("网格与滚动", icon="edit")

    grid_frame = ui.Frame(page3, padding=16)
    grid_frame.pack(fill="x")

    ui.Label(grid_frame, "姓名", style="strong").grid(row=0, column=0, sticky="w", padx=(0, 12), pady=6)
    ui.Entry(grid_frame, placeholder="张三").grid(row=0, column=1, sticky="we", pady=6)
    ui.Label(grid_frame, "邮箱", style="strong").grid(row=1, column=0, sticky="w", padx=(0, 12), pady=6)
    ui.Entry(grid_frame, placeholder="zhangsan@example.com").grid(row=1, column=1, sticky="we", pady=6)
    ui.Button(grid_frame, "提交", primary=True).grid(row=2, column=0, columnspan=2, sticky="e", pady=(8, 0))
    grid_frame.grid_columnconfigure(1, weight=1)

    scroll = ui.ScrollFrame(page3, padding=16)
    scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))
    for i in range(1, 21):
        ui.Label(scroll, f"第 {i:02d} 行：这是可滚动区域里的内容", style="body").pack(anchor="w", pady=4)

    # ---- 底部状态栏 ----
    footer = ui.Frame(app, padx=24, pady=(6, 12))
    footer.pack(fill="x", side="bottom")
    ui.Separator(footer).pack(fill="x", pady=(0, 8))
    ui.Label(footer, textvariable=status, style="caption").pack(side="left")
    ui.Label(footer, "EasyWinUI v0.1", style="caption").pack(side="right")

    app.mainloop()


if __name__ == "__main__":
    main()
