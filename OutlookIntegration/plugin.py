"""Classic Outlook registration UI backed by an isolated packaged worker."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import messagebox, ttk


class Plugin:
    def __init__(self, host, parent):
        self.host = host
        self.parent = parent
        self._closed = False
        self._temporary = tempfile.TemporaryDirectory(prefix="pdfqs_outlook_plugin_")
        self._buttons = []
        self._worker = Path(__file__).resolve().parent / "worker" / "PDFQuickSign.OutlookPlugin.exe"

        frame = ttk.Frame(parent, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="傳統 Outlook 整合", font=("Microsoft JhengHei UI", 15, "bold")).pack(anchor="w")
        ttk.Label(
            frame,
            text=("按需安裝 PDFQuickSign 的傳統 Outlook COM 增益集。註冊範圍僅限目前 Windows 使用者；"
                  "不修改巨集安全設定，也不會自動寄信。操作前請完全關閉 Outlook。"),
            wraplength=620,
            justify="left",
        ).pack(anchor="w", pady=(8, 14))

        box = ttk.LabelFrame(frame, text="目前狀態", padding=12)
        box.pack(fill="x")
        self.status = tk.StringVar(value="正在檢查…")
        ttk.Label(box, textvariable=self.status, wraplength=600, justify="left").pack(anchor="w")

        row = ttk.Frame(frame)
        row.pack(fill="x", pady=14)
        for caption, operation in (
            ("重新檢查", "status"),
            ("啟用／修復整合", "enable"),
            ("移除整合", "disable"),
            ("查看診斷", "diagnostic"),
        ):
            button = ttk.Button(row, text=caption, command=lambda op=operation: self._request(op))
            button.pack(side="left", padx=(0, 6))
            self._buttons.append(button)

        ttk.Label(
            frame,
            text="僅支援 Windows 傳統 Outlook；新版 Outlook 不支援本機 COM 增益集。",
            wraplength=620,
        ).pack(anchor="w", pady=(4, 0))
        parent.after(80, lambda: self._request("status"))
        job = self._external_job()
        if job:
            parent.after(180, lambda path=job: self._import_job(path))

    def run_command(self, command):
        """Open this workspace for the command declared in plugin.json."""
        if command != "manage":
            raise ValueError("不支援的 Outlook 外掛命令：" + str(command))

    def on_workspace_command(self, command):
        """Handle later invocations after the workspace tab already exists."""
        self.run_command(command)

    @staticmethod
    def _external_job():
        try:
            index = sys.argv.index("--plugin-job")
            return sys.argv[index + 1]
        except (ValueError, IndexError):
            return None

    def _call_worker(self, operation, **payload):
        if not self._worker.is_file():
            raise RuntimeError("Outlook 外掛 Worker 遺失，請重新安裝完整 ZIP。")
        request = json.dumps({"operation": operation, **payload}, ensure_ascii=False)
        process = subprocess.run(
            [str(self._worker), "--request"],
            input=request,
            text=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
        try:
            reply = json.loads(process.stdout)
        except (TypeError, ValueError) as exc:
            raise RuntimeError("Outlook Worker 沒有傳回有效結果：" + (process.stderr or process.stdout)[-800:]) from exc
        if process.returncode or not isinstance(reply, dict) or reply.get("ok") is not True:
            raise RuntimeError(str(reply.get("error", "Outlook Worker 執行失敗")))
        return reply.get("result", {})

    def _import_job(self, job_file):
        for button in self._buttons:
            button.configure(state="disabled")
        self.status.set("正在從 Outlook 匯入附件…")

        def work():
            try:
                result = self._call_worker("job", job_file=str(job_file), folder=self._temporary.name)
            except Exception as exc:
                self.parent.after(0, lambda error=str(exc): self._complete("job", None, error))
            else:
                self.parent.after(0, lambda: self._complete("job", result, None))
        threading.Thread(target=work, daemon=True).start()

    def _request(self, operation):
        if operation in ("enable", "disable"):
            question = ("請先完全關閉 Outlook。\n\n確定要啟用／修復整合嗎？" if operation == "enable"
                        else "確定移除目前使用者的 Outlook 整合註冊嗎？")
            if not messagebox.askyesno("Outlook 整合", question, parent=self.parent):
                return
        for button in self._buttons:
            button.configure(state="disabled")
        self.status.set("處理中…")

        def work():
            try:
                result = self._call_worker(operation)
            except Exception as exc:
                if not self._closed:
                    self.parent.after(0, lambda error=str(exc): self._complete(operation, None, error))
            else:
                if not self._closed:
                    self.parent.after(0, lambda: self._complete(operation, result, None))

        threading.Thread(target=work, daemon=True).start()

    def _complete(self, operation, result, error):
        for button in self._buttons:
            button.configure(state="normal")
        if error:
            self.status.set("操作失敗：" + error)
            messagebox.showerror("Outlook 整合失敗", error, parent=self.parent)
            return
        message = str((result or {}).get("message", "完成"))
        if operation == "job":
            paths = list((result or {}).get("paths", ()))
            opened = sum(1 for path in paths if self.host.open_document(path))
            message = f"已從 Outlook 匯入 {opened} 份可簽署文件。"
            self.status.set(message)
            self.host.set_status(message)
            return
        self.status.set(message)
        if operation == "diagnostic":
            messagebox.showinfo("Outlook 載入診斷", message[-5000:], parent=self.parent)
        elif operation in ("enable", "disable"):
            messagebox.showinfo("Outlook 整合", message, parent=self.parent)
            self.parent.after(100, lambda: self._request("status"))

    def can_close(self):
        return True

    def close(self):
        self._closed = True
        self._temporary.cleanup()


def create_plugin(host, parent):
    return Plugin(host, parent)
