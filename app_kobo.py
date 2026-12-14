"""Window to run the Play Books -> Kobo sync on demand."""
from __future__ import annotations

import argparse
import datetime as dt
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parent))
import playbooks_kobo as pk  # noqa: E402

t = pk.t


def open_file(path: Path) -> None:
    if os.name == "nt":
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=False)
    else:
        subprocess.run(["xdg-open", str(path)], check=False)


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.events: queue.Queue = queue.Queue()
        self.running = False
        pk.migrate_legacy_names(pk.home())
        root.title(t("app.title"))
        icon = Path(__file__).resolve().parent / "kobo.ico"
        if os.name == "nt" and icon.is_file():
            root.iconbitmap(default=str(icon))
        root.geometry("580x400")
        root.minsize(460, 300)
        style = ttk.Style(root)
        family = "Segoe UI" if os.name == "nt" else "TkDefaultFont"
        style.configure("Status.TLabel", font=(family, 12, "bold"))
        style.configure("Detail.TLabel", font=(family, 10), foreground="#555555")
        style.configure("Go.TButton", font=(family, 10, "bold"), padding=(14, 6))
        style.configure("Side.TButton", font=(family, 10), padding=(14, 6))
        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        self.status = ttk.Label(frame, style="Status.TLabel")
        self.status.pack(anchor="w")
        self.detail = ttk.Label(frame, style="Detail.TLabel")
        self.detail.pack(anchor="w", pady=(2, 14))
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x")
        self.send = ttk.Button(buttons, text=t("app.send"), style="Go.TButton", command=self.start)
        self.send.pack(side="left")
        ttk.Button(buttons, text=t("app.exclusions"), style="Side.TButton",
                   command=self.open_exclusions).pack(side="left", padx=10)
        self.log = tk.Text(frame, height=12, wrap="word", font=(family, 10), relief="flat",
                           background="#f3f3f3", padx=10, pady=8, state="disabled")
        self.log.pack(fill="both", expand=True, pady=(14, 0))
        pk.LISTENERS.append(lambda message: self.events.put(("line", message)))
        self.refresh()
        root.after(100, self.pump)

    def refresh(self) -> None:
        if not self.running:
            kobo = pk.find_kobo()
            self.status.configure(text=t("app.kobo_on", root=kobo) if kobo else t("app.kobo_off"))
            state = pk.load_state(pk.home()) or {}
            parts = []
            if state.get("last_sync"):
                when = dt.datetime.fromisoformat(state["last_sync"]).strftime("%d/%m/%Y %H:%M")
                parts.append(t("app.last", when=when))
            waiting = sum(1 for r in state.get("volumes", {}).values() if r["status"] == "pending")
            if waiting:
                parts.append(t("app.waiting", n=waiting))
            self.detail.configure(text="  ·  ".join(parts))
        self.root.after(2000, self.refresh)

    def write(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self) -> None:
        if self.running:
            return
        self.running = True
        self.send.configure(state="disabled", text=t("app.sending"))
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        threading.Thread(target=self.work, daemon=True).start()

    def work(self) -> None:
        args = argparse.Namespace(cmd="sync", start=None, scheduled=False, renew=self.ask_renew)
        try:
            code = pk.run(args)
        except Exception as err:  # the window must survive anything, e.g. the Kobo unplugged mid-copy
            pk.log(f"unexpected error: {err!r}")
            self.events.put(("line", t("app.unexpected", err=err)))
            code = 1
        self.events.put(("done", code))

    def ask_renew(self) -> bool:
        answer: dict = {}
        ready = threading.Event()
        self.events.put(("ask", answer, ready))
        ready.wait()
        return answer.get("ok", False)

    def pump(self) -> None:
        while True:
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            if event[0] == "line":
                self.write(event[1])
            elif event[0] == "ask":
                _, answer, ready = event
                answer["ok"] = messagebox.askokcancel(t("app.title"), t("renew.text"), parent=self.root)
                ready.set()
            elif event[0] == "done":
                self.running = False
                self.send.configure(state="normal", text=t("app.send"))
                if event[1] == 0:
                    self.write(t("app.done"))
        self.root.after(100, self.pump)

    def open_exclusions(self) -> None:
        path = pk.home() / pk.EXCLUDE_FILE
        if not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(t("exclude.header"), encoding="utf-8")
        open_file(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--close-after", type=float, help="close the window after N seconds (tests)")
    parser.add_argument("--send", action="store_true", help="press the send button on open (tests)")
    args = parser.parse_args()
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    root = tk.Tk()
    app = App(root)
    if args.send:
        root.after(500, app.start)
    if args.close_after:
        root.after(int(args.close_after * 1000), root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
