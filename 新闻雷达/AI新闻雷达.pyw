# -*- coding: utf-8 -*-
"""AI 新闻雷达 · 桌面窗口。双击桌面图标打开。只用 Python 自带的库。"""
import json
import os
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import ttk

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NEWS = Path(os.environ.get("AI_NEWS_DIR") or ROOT / "每日新闻")
SCRIPT = HERE / "抓新闻.py"
PY = Path(sys.executable).with_name("python.exe")
if not PY.exists():
    PY = Path(sys.executable)

FONT = ("Microsoft YaHei UI", 11)
BIG = ("Microsoft YaHei UI", 15, "bold")
BG, CARD, ACCENT, MUTED = "#f5f6f8", "#ffffff", "#2563eb", "#6b7280"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AI 新闻雷达")
        k = self.winfo_fpixels("1i") / 96  # 按屏幕缩放比例放大窗口
        w, h = int(1180 * k), int(760 * k)
        w, h = min(w, self.winfo_screenwidth() - 40), min(h, self.winfo_screenheight() - 80)
        self.geometry(f"{w}x{h}+20+20")
        self.minsize(int(800 * k), int(500 * k))
        self.configure(bg=BG)
        self.links = {}

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", font=FONT, background=BG)
        style.configure("TButton", padding=(14, 6))
        style.configure("Accent.TButton", background=ACCENT, foreground="white")
        style.map("Accent.TButton", background=[("active", "#1d4ed8"), ("disabled", "#93c5fd")])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 7), background="#e5e7eb", foreground=MUTED)
        style.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", ACCENT)])
        style.configure("Treeview", rowheight=30, font=FONT)
        style.configure("Treeview.Heading", font=("Microsoft YaHei UI", 10, "bold"))

        # 顶部
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(top, text="AI 新闻雷达", font=BIG, bg=BG).pack(side="left")
        self.status = tk.Label(top, text="", font=FONT, fg=MUTED, bg=BG)
        self.status.pack(side="left", padx=16)
        ttk.Button(top, text="打开文件夹", command=self.open_folder).pack(side="right", padx=4)
        ttk.Button(top, text="复制 5 条全文", command=self.copy_five).pack(side="right", padx=4)
        self.fetch_btn = ttk.Button(top, text="获取最新", style="Accent.TButton", command=self.fetch)
        self.fetch_btn.pack(side="right", padx=4)

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        # 左：日期
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="y")
        tk.Label(left, text="日期", font=FONT, fg=MUTED, bg=BG).pack(anchor="w")
        self.dates = tk.Listbox(left, width=13, font=FONT, activestyle="none", bd=0,
                                highlightthickness=0, selectbackground=ACCENT, exportselection=False)
        self.dates.pack(fill="y", expand=True, pady=4)
        self.dates.bind("<<ListboxSelect>>", lambda e: self.show_day())

        # 右：两个页签
        self.tabs = ttk.Notebook(body)
        self.tabs.pack(side="left", fill="both", expand=True, padx=(12, 0))

        f1 = tk.Frame(self.tabs, bg=CARD)
        self.five = tk.Text(f1, wrap="char", font=("Microsoft YaHei UI", 12), bd=0, padx=20, pady=16,
                            spacing1=2, spacing3=6, bg=CARD)
        sb1 = ttk.Scrollbar(f1, command=self.five.yview)
        self.five.configure(yscrollcommand=sb1.set)
        sb1.pack(side="right", fill="y")
        self.five.pack(fill="both", expand=True)
        self.five.tag_configure("h1", font=("Microsoft YaHei UI", 17, "bold"), spacing3=10)
        self.five.tag_configure("h2", font=("Microsoft YaHei UI", 14, "bold"), foreground=ACCENT, spacing1=14)
        self.five.tag_configure("muted", foreground=MUTED)
        self.five.tag_configure("link", foreground=ACCENT, underline=True)
        self.five.tag_bind("link", "<Button-1>", self.click_link)
        self.five.tag_bind("link", "<Enter>", lambda e: self.five.config(cursor="hand2"))
        self.five.tag_bind("link", "<Leave>", lambda e: self.five.config(cursor=""))
        self.tabs.add(f1, text="今日 5 条（大白话）")

        f2 = tk.Frame(self.tabs, bg=CARD)
        cols = ("score", "title", "source", "form", "heat")
        self.tree = ttk.Treeview(f2, columns=cols, show="headings")
        for c, t, w in [("score", "分数", 60), ("title", "标题（双击打开原文）", 560),
                        ("source", "来源", 170), ("form", "形式", 70), ("heat", "热度", 160)]:
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w", stretch=(c == "title"))
        self.tree.tag_configure("group", background="#eef2ff", font=("Microsoft YaHei UI", 11, "bold"))
        self.tree.tag_configure("warn", foreground="#b45309")
        sb2 = ttk.Scrollbar(f2, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb2.set)
        sb2.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", self.open_row)
        self.tree.bind("<<TreeviewSelect>>", self.show_summary)
        self.summary = tk.Label(f2, text="", font=FONT, fg=MUTED, bg=CARD, anchor="w", justify="left",
                                wraplength=1000, padx=12, pady=8)
        self.summary.pack(fill="x")
        self.tabs.add(f2, text="全部候选（机器初筛）")

        self.load_dates()
        self.after(300, self.fetch)  # 一打开就去取云端最新内容

    # ---------- 数据 ----------
    def load_dates(self, select=None):
        NEWS.mkdir(parents=True, exist_ok=True)
        days = sorted([p.name for p in NEWS.iterdir() if p.is_dir()], reverse=True)
        self.dates.delete(0, "end")
        for d in days:
            self.dates.insert("end", d)
        if days:
            i = days.index(select) if select in days else 0
            self.dates.selection_set(i)
            self.show_day()
        else:
            self.status.config(text="还没有新闻，点「获取最新」")

    def day(self):
        sel = self.dates.curselection()
        return self.dates.get(sel[0]) if sel else None

    def show_day(self):
        d = self.day()
        if not d:
            return
        folder = NEWS / d
        # 今日 5 条
        t = self.five
        t.config(state="normal")
        t.delete("1.0", "end")
        self.links.clear()
        f5 = folder / "今日5条.md"
        if f5.exists():
            self.render_md(f5.read_text(encoding="utf-8"))
        else:
            t.insert("end", "这一天的「今日 5 条」还没写好。\n\n", "h2")
            t.insert("end", "每天早上 8 点，Claude 会自动挑 5 条、核实、写成大白话，放在这里。\n"
                            "（要求电脑和 Claude 桌面版开着。）\n\n"
                            "现在可以先看「全部候选」页签里机器抓到的新闻。", "muted")
        t.config(state="disabled")
        # 候选
        self.tree.delete(*self.tree.get_children())
        self.rows = {}
        fj = folder / "候选.json"
        n = 0
        if fj.exists():
            data = json.loads(fj.read_text(encoding="utf-8"))
            for group, key in [("推荐", "推荐"), ("其余", "其余")]:
                items = data.get(key, [])
                if not items:
                    continue
                g = self.tree.insert("", "end", values=("", f"—— {group}（{len(items)} 条）——", "", "", ""),
                                     tags=("group",))
                for it in items:
                    tags = ("warn",) if it.get("flags") else ()
                    iid = self.tree.insert("", "end", values=(it.get("score", ""), it["title"], it["source"],
                                                               it["form"], it.get("heat_label") or "-"), tags=tags)
                    self.rows[iid] = it
                    n += 1
            self.status.config(text=f"{d}：候选 {n} 条" + ("，5 条已写好" if f5.exists() else "，5 条还没写"))
        else:
            self.status.config(text=f"{d}：还没有候选")

    def render_md(self, text):
        import re
        t = self.five
        for line in text.splitlines():
            if line.startswith("```"):
                continue
            tag = None
            if line.startswith("# "):
                line, tag = line[2:], "h1"
            elif line.startswith("## "):
                line, tag = line[3:], "h2"
            elif line.strip() == "---":
                t.insert("end", "\n")
                continue
            line = line.replace("**", "")
            pos = 0
            for m in re.finditer(r"\[([^\]]+)\]\((https?://[^)]+)\)|(https?://\S+)", line):
                t.insert("end", line[pos:m.start()], tag)
                label, url = (m.group(1), m.group(2)) if m.group(2) else (m.group(3), m.group(3))
                lt = f"link{len(self.links)}"
                self.links[lt] = url
                t.insert("end", label, ("link", lt))
                pos = m.end()
            t.insert("end", line[pos:] + "\n", tag)

    # ---------- 操作 ----------
    def click_link(self, e):
        for tag in self.five.tag_names(f"@{e.x},{e.y}"):
            if tag in self.links:
                webbrowser.open(self.links[tag])

    def open_row(self, e):
        iid = self.tree.focus()
        if iid in self.rows:
            webbrowser.open(self.rows[iid]["url"])

    def show_summary(self, e):
        it = self.rows.get(self.tree.focus())
        if not it:
            self.summary.config(text="")
            return
        s = it.get("summary") or "（没有摘要）"
        if it.get("flags"):
            s += "\n⚠️ " + "；".join(it["flags"])
        if it.get("also"):
            s += "\n也报道了：" + "、".join(a["source"] for a in it["also"])
        self.summary.config(text=s)

    def copy_five(self):
        d = self.day()
        f5 = NEWS / d / "今日5条.md" if d else None
        if not f5 or not f5.exists():
            self.status.config(text="这一天的 5 条还没写好，没东西可复制")
            return
        self.clipboard_clear()
        self.clipboard_append(f5.read_text(encoding="utf-8"))
        self.status.config(text="已复制 5 条全文，可以粘贴去改稿了")

    def open_folder(self):
        d = self.day()
        os.startfile(NEWS / d if d else NEWS)

    def fetch(self):
        """从 GitHub 取云端写好、复核过的最新内容（git pull）。"""
        self.fetch_btn.config(state="disabled")
        self.status.config(text="正在取最新内容……")

        def work():
            flags = 0x08000000 if os.name == "nt" else 0  # 不弹黑窗口
            try:
                p = subprocess.run(["git", "pull", "--ff-only", "-q"], cwd=str(ROOT), capture_output=True,
                                   text=True, encoding="utf-8", errors="replace", creationflags=flags,
                                   timeout=60)
                ok = p.returncode == 0
                msg = "已是最新内容" if ok else "取不到最新内容（可能没联网），先显示电脑上已有的"
            except Exception:
                ok, msg = False, "取不到最新内容（可能没联网），先显示电脑上已有的"
            self.after(0, lambda: self.done(msg, ok))

        threading.Thread(target=work, daemon=True).start()

    def done(self, msg, ok):
        self.fetch_btn.config(state="normal")
        self.load_dates()
        self.status.config(text=msg)


if __name__ == "__main__":
    try:  # 高分屏下字不发虚
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    App().mainloop()
