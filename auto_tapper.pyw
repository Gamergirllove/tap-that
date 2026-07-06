"""
Auto Tapper Overlay
- Drag the pink overlay box over the spot you want tapped (e.g. the like/tap zone in your browser)
- Set taps per second on the control panel
- Hit START: the overlay becomes click-through and taps the center of the box
- Hit STOP (or press Esc while the control panel is focused) to stop

Windows 10 / Python 3.11 - no pip installs needed (pure stdlib + ctypes)
"""

import ctypes
import ctypes.wintypes as wt
import threading
import time
import tkinter as tk

# ---------- Win32 setup ----------
user32 = ctypes.windll.user32
user32.SetProcessDPIAware()

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020

INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_ABSOLUTE = 0x8000

SM_CXSCREEN = 0
SM_CYSCREEN = 1

VK_CONTROL = 0x11
VK_9 = 0x39


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wt.LONG),
        ("dy", wt.LONG),
        ("mouseData", wt.DWORD),
        ("dwFlags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]

    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _U)]


def _abs_coords(x, y):
    sw = user32.GetSystemMetrics(SM_CXSCREEN)
    sh = user32.GetSystemMetrics(SM_CYSCREEN)
    return int(x * 65535 / sw), int(y * 65535 / sh)


def send_click(x, y):
    ax, ay = _abs_coords(x, y)
    flags_move = MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
    inputs = (INPUT * 3)(
        INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(ax, ay, 0, flags_move, 0, None)),
        INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(ax, ay, 0, MOUSEEVENTF_LEFTDOWN, 0, None)),
        INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(ax, ay, 0, MOUSEEVENTF_LEFTUP, 0, None)),
    )
    user32.SendInput(3, ctypes.byref(inputs), ctypes.sizeof(INPUT))


def set_click_through(hwnd, enable):
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    if enable:
        style |= WS_EX_LAYERED | WS_EX_TRANSPARENT
    else:
        style &= ~WS_EX_TRANSPARENT
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)


# ---------- App ----------
class AutoTapper:
    def __init__(self):
        self.running = False
        self.worker = None

        # --- control panel ---
        self.root = tk.Tk()
        self.root.title("Auto Tapper")
        self.root.geometry("260x220+40+40")
        self.root.attributes("-topmost", True)
        self.root.configure(bg="#1e1e2e")
        self.root.resizable(False, False)

        tk.Label(self.root, text="AUTO TAPPER", fg="#f5c2e7", bg="#1e1e2e",
                 font=("Segoe UI", 13, "bold")).pack(pady=(10, 2))
        tk.Label(self.root, text="drag the pink box over the tap zone",
                 fg="#a6adc8", bg="#1e1e2e", font=("Segoe UI", 8)).pack()

        tk.Label(self.root, text="Taps per second", fg="#cdd6f4", bg="#1e1e2e",
                 font=("Segoe UI", 9)).pack(pady=(10, 0))
        self.cps = tk.IntVar(value=8)
        tk.Scale(self.root, from_=1, to=25, orient="horizontal", variable=self.cps,
                 bg="#1e1e2e", fg="#cdd6f4", highlightthickness=0,
                 troughcolor="#313244", length=200).pack()

        self.btn = tk.Button(self.root, text="START", command=self.toggle,
                             bg="#a6e3a1", fg="#11111b", font=("Segoe UI", 12, "bold"),
                             width=14, relief="flat", cursor="hand2")
        self.btn.pack(pady=10)

        self.status = tk.Label(self.root, text="idle", fg="#6c7086", bg="#1e1e2e",
                               font=("Segoe UI", 9))
        self.status.pack()

        tk.Label(self.root, text="Ctrl+9 = stop (global)", fg="#6c7086",
                 bg="#1e1e2e", font=("Segoe UI", 8)).pack()

        self.root.bind("<Escape>", lambda e: self.stop())
        self.root.protocol("WM_DELETE_WINDOW", self.quit)

        # global stop hotkey: Ctrl+9 (works even when app isn't focused)
        self._alive = True
        threading.Thread(target=self._hotkey_watcher, daemon=True).start()

        # --- overlay (60% transparent) ---
        self.overlay = tk.Toplevel(self.root)
        self.overlay.overrideredirect(True)
        self.overlay.geometry("140x140+600+400")
        self.overlay.attributes("-topmost", True)
        self.overlay.attributes("-alpha", 0.4)  # 60% transparent
        self.overlay.configure(bg="#f38ba8")

        self.ov_label = tk.Label(self.overlay, text="TAP\nZONE", bg="#f38ba8",
                                 fg="#11111b", font=("Segoe UI", 14, "bold"))
        self.ov_label.place(relx=0.5, rely=0.22, anchor="center")

        # precision dot at exact center = exact tap point
        c = tk.Canvas(self.overlay, width=14, height=14, bg="#f38ba8",
                      highlightthickness=0)
        c.create_oval(4, 4, 10, 10, fill="#11111b")
        c.create_line(7, 0, 7, 14, fill="#11111b")
        c.create_line(0, 7, 14, 7, fill="#11111b")
        c.place(relx=0.5, rely=0.5, anchor="center")
        c.bind("<Button-1>", self._drag_start)
        c.bind("<B1-Motion>", self._drag_move)

        for w in (self.overlay, self.ov_label):
            w.bind("<Button-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)

        self.overlay.update_idletasks()
        self.hwnd = int(self.overlay.frame(), 16) if isinstance(self.overlay.frame(), str) else user32.GetParent(self.overlay.winfo_id())

    # ---- dragging ----
    def _drag_start(self, e):
        self._dx, self._dy = e.x, e.y

    def _drag_move(self, e):
        x = self.overlay.winfo_pointerx() - self._dx
        y = self.overlay.winfo_pointery() - self._dy
        self.overlay.geometry(f"+{x}+{y}")

    # ---- tap loop ----
    def _center(self):
        self.overlay.update_idletasks()
        x = self.overlay.winfo_rootx() + self.overlay.winfo_width() // 2
        y = self.overlay.winfo_rooty() + self.overlay.winfo_height() // 2
        return x, y

    def _loop(self):
        cycle_start = time.time()
        while self.running:
            elapsed = time.time() - cycle_start
            if elapsed >= 5.0:  # tapped for 5s -> break for 4s
                self.root.after(0, lambda: self.status.config(text="break...", fg="#f9e2af"))
                end = time.time() + 4.0
                while self.running and time.time() < end:
                    time.sleep(0.05)
                if not self.running:
                    return
                self.root.after(0, lambda: self.status.config(text="tapping...", fg="#a6e3a1"))
                cycle_start = time.time()
                continue
            x, y = self._center()
            send_click(x, y)
            time.sleep(max(0.001, 1.0 / self.cps.get()))

    # ---- global hotkey (Ctrl+9) ----
    def _hotkey_watcher(self):
        was_down = False
        while self._alive:
            down = (user32.GetAsyncKeyState(VK_CONTROL) & 0x8000) and \
                   (user32.GetAsyncKeyState(VK_9) & 0x8000)
            if down and not was_down:
                self.root.after(0, self.stop)
            was_down = bool(down)
            time.sleep(0.03)

    # ---- controls ----
    def toggle(self):
        self.stop() if self.running else self.start()

    def start(self):
        if self.running:
            return
        self.running = True
        hwnd = user32.GetParent(self.overlay.winfo_id())
        set_click_through(hwnd, True)  # taps pass through the box
        self.overlay.attributes("-alpha", 0.4)
        self.btn.config(text="STOP", bg="#f38ba8")
        self.status.config(text="tapping...", fg="#a6e3a1")
        self.worker = threading.Thread(target=self._loop, daemon=True)
        self.worker.start()

    def stop(self):
        if not self.running:
            return
        self.running = False
        hwnd = user32.GetParent(self.overlay.winfo_id())
        set_click_through(hwnd, False)
        self.btn.config(text="START", bg="#a6e3a1")
        self.status.config(text="idle", fg="#6c7086")

    def quit(self):
        self.running = False
        self._alive = False
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    AutoTapper().run()
