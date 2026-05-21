"""tkinter GUI"""
from __future__ import annotations

import os
import subprocess
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import EVENTS, __version__
from . import installer, manager
from .paths import claude_home, settings_file, sounds_dir

PAD = 8


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"Claude Code 音效管理器 v{__version__}")
        self.geometry("720x520")
        self.minsize(640, 460)

        self._build_style()
        self._build_layout()
        self.refresh()

    # ── UI 构建 ──────────────────────────────────────────────────────
    def _build_style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("vista")
        except tk.TclError:
            pass
        style.configure("Status.TLabel", font=("Segoe UI", 9))
        style.configure("Title.TLabel", font=("Segoe UI", 11, "bold"))

    def _build_layout(self) -> None:
        # 顶部状态栏
        top = ttk.Frame(self, padding=PAD)
        top.pack(fill="x")

        self.var_install = tk.StringVar(value="—")
        self.var_hooks = tk.StringVar(value="—")

        ttk.Label(top, text="脚本部署:", style="Status.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(top, textvariable=self.var_install, style="Status.TLabel").grid(
            row=0, column=1, sticky="w", padx=(4, 16)
        )
        ttk.Label(top, text="Hooks 注册:", style="Status.TLabel").grid(row=0, column=2, sticky="w")
        ttk.Label(top, textvariable=self.var_hooks, style="Status.TLabel").grid(
            row=0, column=3, sticky="w", padx=(4, 16)
        )

        self.btn_install = ttk.Button(top, text="安装", command=self.on_install)
        self.btn_install.grid(row=0, column=4, padx=4)
        self.btn_toggle_hooks = ttk.Button(top, text="启用 Hooks", command=self.on_toggle_hooks)
        self.btn_toggle_hooks.grid(row=0, column=5, padx=4)
        self.btn_uninstall = ttk.Button(top, text="卸载", command=self.on_uninstall)
        self.btn_uninstall.grid(row=0, column=6, padx=4)

        # 分隔
        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=PAD)

        # 表格区
        mid = ttk.Frame(self, padding=PAD)
        mid.pack(fill="both", expand=True)

        ttk.Label(mid, text="事件音效", style="Title.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 4))

        cols = ("status", "event", "label", "file")
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", height=8)
        self.tree.heading("status", text="状态")
        self.tree.heading("event", text="事件名")
        self.tree.heading("label", text="触发时机")
        self.tree.heading("file", text="音效文件")
        self.tree.column("status", width=60, anchor="center")
        self.tree.column("event", width=130, anchor="w")
        self.tree.column("label", width=170, anchor="w")
        self.tree.column("file", width=270, anchor="w")
        self.tree.grid(row=1, column=0, columnspan=4, sticky="nsew")
        mid.rowconfigure(1, weight=1)
        mid.columnconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._update_buttons())
        self.tree.bind("<Double-1>", lambda _e: self.on_play())

        # 操作按钮行
        actions = ttk.Frame(mid)
        actions.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(8, 0))
        self.btn_enable = ttk.Button(actions, text="启用", command=self.on_enable, state="disabled")
        self.btn_disable = ttk.Button(actions, text="禁用", command=self.on_disable, state="disabled")
        self.btn_play = ttk.Button(actions, text="试听 ▶", command=self.on_play, state="disabled")
        self.btn_replace = ttk.Button(actions, text="替换音效…", command=self.on_replace, state="disabled")
        for i, b in enumerate(
            (self.btn_enable, self.btn_disable, self.btn_play, self.btn_replace)
        ):
            b.grid(row=0, column=i, padx=(0, 6))

        # 底部
        bot = ttk.Frame(self, padding=PAD)
        bot.pack(fill="x")
        ttk.Button(bot, text="打开音效目录", command=self.on_open_sounds).pack(side="left")
        ttk.Button(bot, text="打开 settings.json", command=self.on_open_settings).pack(
            side="left", padx=6
        )
        ttk.Button(bot, text="刷新", command=self.refresh).pack(side="right")

    # ── 数据刷新 ─────────────────────────────────────────────────────
    def refresh(self) -> None:
        installed = installer.is_installed()
        hooked = installer.is_hooks_registered()

        self.var_install.set("✓ 已部署" if installed else "✗ 未部署")
        self.var_hooks.set("✓ 已注册" if hooked else "✗ 未注册")

        self.btn_install.config(text="重新部署" if installed else "安装")
        self.btn_toggle_hooks.config(text="禁用 Hooks" if hooked else "启用 Hooks")
        self.btn_uninstall.config(state="normal" if (installed or hooked) else "disabled")

        # 填充事件表
        sel = self._selected_event()
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        for state in manager.get_states():
            status = "● 启用" if state.enabled else "○ 禁用"
            file_disp = ""
            if state.active_file:
                file_disp = state.active_file.name
            elif state.disabled_file:
                file_disp = f"({state.disabled_file.name})"
            else:
                file_disp = "—"
            self.tree.insert(
                "", "end", iid=state.event,
                values=(status, state.event, state.label, file_disp),
            )
        if sel and self.tree.exists(sel):
            self.tree.selection_set(sel)
        self._update_buttons()

    def _selected_event(self) -> str | None:
        sel = self.tree.selection() if hasattr(self, "tree") else ()
        return sel[0] if sel else None

    def _update_buttons(self) -> None:
        ev = self._selected_event()
        if not ev:
            for b in (self.btn_enable, self.btn_disable, self.btn_play, self.btn_replace):
                b.config(state="disabled")
            return
        state = manager.get_state(ev)
        if not state:
            return
        self.btn_replace.config(state="normal")
        self.btn_play.config(state="normal" if state.active_file else "disabled")
        self.btn_enable.config(state="disabled" if state.enabled else "normal" if state.disabled_file else "disabled")
        self.btn_disable.config(state="normal" if state.enabled else "disabled")

    # ── 顶部按钮 handlers ────────────────────────────────────────────
    def on_install(self) -> None:
        try:
            installer.deploy_files(overwrite_sounds=False)
            if not installer.is_hooks_registered():
                installer.register_hooks()
            messagebox.showinfo("安装完成", "脚本和默认音效已部署,hooks 已注册。\n\n重启 Claude Code 后生效。")
        except Exception as e:
            messagebox.showerror("安装失败", str(e))
        self.refresh()

    def on_toggle_hooks(self) -> None:
        try:
            if installer.is_hooks_registered():
                installer.unregister_hooks()
            else:
                installer.register_hooks()
        except Exception as e:
            messagebox.showerror("操作失败", str(e))
        self.refresh()

    def on_uninstall(self) -> None:
        if not messagebox.askyesno(
            "确认卸载",
            "将取消注册 hooks 并删除 play-sound.sh。\n\n音效文件夹是否一并删除?",
        ):
            return
        remove = messagebox.askyesno("删除音效?", "同时删除 ~/.claude/sounds/ 整个目录?\n(选否则保留你的音效文件)")
        try:
            installer.uninstall(remove_sounds=remove)
            messagebox.showinfo("已卸载", "完成。")
        except Exception as e:
            messagebox.showerror("卸载失败", str(e))
        self.refresh()

    # ── 事件操作 handlers ────────────────────────────────────────────
    def on_enable(self) -> None:
        ev = self._selected_event()
        if not ev:
            return
        if not manager.enable(ev):
            messagebox.showwarning("启用失败", "找不到该事件的备份音效。\n请用「替换音效」选择一个文件。")
        self.refresh()

    def on_disable(self) -> None:
        ev = self._selected_event()
        if not ev:
            return
        manager.disable(ev)
        self.refresh()

    def on_play(self) -> None:
        ev = self._selected_event()
        if not ev:
            return
        if not manager.play(ev):
            messagebox.showwarning(
                "试听失败",
                "找不到该事件的音效文件,且 bash / PowerShell 都不可用。\n"
                "请先「替换音效」选择一个文件,或点「安装」部署默认音效。",
            )

    def on_replace(self) -> None:
        ev = self._selected_event()
        if not ev:
            return
        path = filedialog.askopenfilename(
            title=f"为 {ev} 选择音效文件",
            filetypes=[("音频文件", "*.wav *.mp3 *.m4a *.wma *.aac *.flac *.ogg"), ("所有文件", "*.*")],
        )
        if not path:
            return
        try:
            manager.replace(ev, Path(path))
        except Exception as e:
            messagebox.showerror("替换失败", str(e))
        self.refresh()

    # ── 底部 handlers ────────────────────────────────────────────────
    def on_open_sounds(self) -> None:
        sd = sounds_dir()
        sd.mkdir(parents=True, exist_ok=True)
        os.startfile(str(sd))  # noqa: S606  Windows-only

    def on_open_settings(self) -> None:
        sf = settings_file()
        if not sf.exists():
            messagebox.showwarning("文件不存在", str(sf))
            return
        try:
            os.startfile(str(sf))
        except OSError:
            subprocess.Popen(["notepad", str(sf)])


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
