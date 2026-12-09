"""Frozen Windows desktop launcher for 回溯 (native WebView2 window)."""
from __future__ import annotations

import ctypes
import os
import socket
import sys
import threading
import time
import traceback
import urllib.request
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8766
APP = "回溯"
APP_DIR = "Huisu"
URL = f"http://{HOST}:{PORT}/"

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def base_dir() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def data_root() -> Path:
    local = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    folder = local / APP_DIR
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def log(message: str) -> None:
    try:
        path = data_root() / "app.log"
        if path.exists() and path.stat().st_size > 2 * 1024 * 1024:
            path.unlink()
        with path.open("a", encoding="utf-8") as fh:
            fh.write(message.rstrip() + "\n")
    except OSError:
        pass


def message(text: str) -> None:
    try:
        ctypes.windll.user32.MessageBoxW(0, text, APP, 0x10)
    except Exception:
        pass


def port_open() -> bool:
    try:
        with socket.create_connection((HOST, PORT), timeout=0.35):
            return True
    except OSError:
        return False


def app_ready() -> bool:
    try:
        with urllib.request.urlopen(URL + "api/state/info", timeout=1.5) as response:
            return response.status == 200
    except Exception:
        return False


def apply_rounded_corners() -> None:
    """Ask DWM for Windows 11 rounded corners on the frameless window."""
    try:
        hwnd = ctypes.windll.user32.FindWindowW(None, APP)
        if not hwnd:
            return
        _set_window_rounding(hwnd, True)
    except Exception:
        log("ROUND CORNERS ERROR\n" + traceback.format_exc())


class _RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class _MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", _RECT),
                ("rcWork", _RECT), ("dwFlags", ctypes.c_ulong)]


def _window_handle() -> int:
    return int(ctypes.windll.user32.FindWindowW(None, APP) or 0)


def _set_window_rounding(hwnd: int, rounded: bool) -> None:
    """Square off a maximized/fullscreen window and drop its 1px DWM border."""
    if not hwnd:
        return
    try:
        dwm = ctypes.windll.dwmapi
        preference = ctypes.c_int(2 if rounded else 1)
        dwm.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(preference), ctypes.sizeof(preference))
        # Windows 11: remove the native resize border while fullscreen.
        color = ctypes.c_uint(0xFFFFFFFF if rounded else 0xFFFFFFFE)
        dwm.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(color), ctypes.sizeof(color))
    except Exception:
        log("WINDOW FRAME ERROR\n" + traceback.format_exc())


def _set_native_fullscreen(window, enable: bool) -> bool:
    hwnd = _window_handle()
    if not hwnd:
        return False
    user32 = ctypes.windll.user32
    get_long = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
    set_long = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
    get_long.restype = ctypes.c_longlong
    set_long.restype = ctypes.c_longlong
    get_long.argtypes = [ctypes.c_void_p, ctypes.c_int]
    set_long.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_longlong]
    try:
        if enable:
            style = int(get_long(hwnd, -16)) & 0xFFFFFFFF
            exstyle = int(get_long(hwnd, -20)) & 0xFFFFFFFF
            rect = _RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            was_zoomed = bool(user32.IsZoomed(hwnd))
            monitor = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
            info = _MONITORINFO()
            info.cbSize = ctypes.sizeof(info)
            if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
                return False
            window._fullscreen_state = {
                "style": style, "exstyle": exstyle,
                "rect": (rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top),
                "zoomed": was_zoomed,
            }
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            # WS_POPUP without caption/thick frame/resize buttons.
            popup = 0x80000000
            mask = 0x00C00000 | 0x00040000 | 0x00020000 | 0x00010000 | 0x00080000
            set_long(hwnd, -16, ctypes.c_longlong(((style & ~mask) | popup) & 0xFFFFFFFF))
            set_long(hwnd, -20, ctypes.c_longlong((exstyle & ~0x00000301) & 0xFFFFFFFF))
            user32.SetWindowPos(
                hwnd, ctypes.c_void_p(-1),
                info.rcMonitor.left, info.rcMonitor.top,
                info.rcMonitor.right - info.rcMonitor.left,
                info.rcMonitor.bottom - info.rcMonitor.top,
                0x0020 | 0x0040,  # SWP_FRAMECHANGED | SWP_SHOWWINDOW
            )
            _set_window_rounding(hwnd, False)
            user32.SetForegroundWindow(hwnd)
            user32.SetFocus(hwnd)
            return True
        state = getattr(window, "_fullscreen_state", None)
        if not state:
            return True
        set_long(hwnd, -16, ctypes.c_longlong(state["style"]))
        set_long(hwnd, -20, ctypes.c_longlong(state["exstyle"]))
        if state["zoomed"]:
            user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
            _set_window_rounding(hwnd, False)
        else:
            x, y, w, h = state["rect"]
            user32.ShowWindow(hwnd, 9)
            user32.SetWindowPos(
                hwnd, ctypes.c_void_p(-2), x, y, w, h,
                0x0020 | 0x0040,  # SWP_FRAMECHANGED | SWP_SHOWWINDOW
            )
            _set_window_rounding(hwnd, True)
        window._fullscreen_state = None
        user32.SetForegroundWindow(hwnd)
        return True
    except Exception:
        log("FULLSCREEN ERROR\n" + traceback.format_exc())
        return False


def stop_server() -> None:
    try:
        from vocab import server
        server.shutdown()
    except Exception:
        log("STOP SERVER ERROR\n" + traceback.format_exc())


def request_restore() -> bool:
    """Ask the running app to restore its WebView before focusing it."""
    try:
        request = urllib.request.Request(
            URL + "api/window/restore",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status == 200
    except Exception:
        return False


def focus_existing() -> bool:
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, APP)
        if not hwnd:
            return False
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0043)  # NOMOVE|NOSIZE|SHOWWINDOW
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        user32.SetFocus(hwnd)
        return True
    except Exception:
        return False


class WindowApi:
    """Small JS bridge for the custom frameless title bar."""

    def __init__(self) -> None:
        self._window = None
        self._maximized = False
        self._fullscreen = False
        self._fullscreen_state = None

    def minimize(self) -> None:
        if self._window:
            self._window.minimize()

    def toggle_maximize(self) -> bool:
        if not self._window:
            return False
        if self._maximized:
            self._window.restore()
            self._maximized = False
            threading.Timer(0.12, lambda: _set_window_rounding(_window_handle(), True)).start()
        else:
            self._window.maximize()
            self._maximized = True
            threading.Timer(0.12, lambda: _set_window_rounding(_window_handle(), False)).start()
        return self._maximized

    def close_window(self) -> None:
        stop_server()
        if self._window:
            self._window.destroy()
        # Guarantee the process does not linger holding 8766 after the window is gone.
        threading.Timer(1.0, lambda: os._exit(0)).start()

    def window_bounds(self) -> dict:
        if not self._window:
            return {}
        try:
            return {"width": self._window.width, "height": self._window.height}
        except Exception:
            return {}

    def resize_window(self, width, height, anchor: str = "se") -> bool:
        if not self._window:
            return False
        try:
            from webview.window import FixPoint
            fixes = {
                "e": FixPoint.NORTH | FixPoint.WEST,
                "s": FixPoint.NORTH | FixPoint.WEST,
                "se": FixPoint.NORTH | FixPoint.WEST,
                "w": FixPoint.EAST | FixPoint.NORTH,
                "n": FixPoint.SOUTH | FixPoint.WEST,
                "nw": FixPoint.EAST | FixPoint.SOUTH,
                "ne": FixPoint.SOUTH | FixPoint.WEST,
                "sw": FixPoint.EAST | FixPoint.NORTH,
            }
            w = max(1040, int(width))
            h = max(680, int(height))
            self._window.resize(w, h, fixes.get(anchor, fixes["se"]))
            return True
        except Exception:
            return False

    def choose_directory(self, current: str = "") -> str:
        """Native folder picker used by settings; returns "" on cancel."""
        if not self._window:
            return ""
        try:
            import webview
            result = self._window.create_file_dialog(
                webview.FileDialog.FOLDER,
                directory=str(current or ""),
                allow_multiple=False,
            )
        except Exception:
            log("CHOOSE DIRECTORY ERROR\n" + traceback.format_exc())
            return ""
        if not result:
            return ""
        if isinstance(result, (list, tuple)):
            return str(result[0]) if result else ""
        return str(result)

    def set_fullscreen(self, flag: bool) -> bool:
        want = bool(flag)
        if not self._window:
            return False
        if want and not self._fullscreen:
            self._fullscreen = True
            if not _set_native_fullscreen(self, True):
                self._window.toggle_fullscreen()
        elif not want and self._fullscreen:
            self._fullscreen = False
            if not _set_native_fullscreen(self, False):
                self._window.toggle_fullscreen()
                if self._maximized:
                    self._window.maximize()
        return self._fullscreen


def run_server() -> None:
    try:
        from vocab import server
        server.serve(host=HOST, port=PORT, open_browser=False)
    except Exception:
        log("SERVER ERROR\n" + traceback.format_exc())


def _sanitize_tool_path(ffmpeg: Path) -> None:
    """Give child tools a minimal, self-contained PATH.

    Installer-launched processes inherit the installer's environment.  A
    broken junction in the user PATH (for example a temporarily unavailable
    tool package) otherwise makes subprocess/CreateProcess fail with
    WinError 448 before bundled ffmpeg/yt-dlp can run.
    """
    if not getattr(sys, "frozen", False):
        return
    system_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    candidates = []
    if ffmpeg.is_dir():
        candidates.append(str(ffmpeg))
    candidates.append(str(Path(sys.executable).resolve().parent))
    candidates.append(str(system_root / "System32"))
    candidates.append(str(system_root))
    candidates.append(str(system_root / "System32" / "Wbem"))
    seen = set()
    clean = []
    for item in candidates:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            clean.append(item)
    os.environ["PATH"] = os.pathsep.join(clean)


def main() -> int:
    base = base_dir()
    ffmpeg = base / "ffmpeg"
    _sanitize_tool_path(ffmpeg)
    if getattr(sys, "frozen", False):
        log("PATH sanitized for bundled tools")
    os.environ.setdefault("VOCAB_FROZEN", "1")

    try:
        stream = (data_root() / "app.log").open("a", encoding="utf-8", buffering=1)
        sys.stdout = stream
        sys.stderr = stream
    except OSError:
        pass

    if port_open():
        # A just-closed window can leave the server shutting down for a moment.
        # Wait for it to release the port, or bring an existing window forward.
        for _ in range(50):
            if app_ready():
                request_restore()
                if focus_existing():
                    log("focused existing instance")
                    return 0
            if not port_open():
                break
            time.sleep(0.1)
        if port_open():
            if app_ready() and focus_existing():
                return 0
            message(f"端口 {PORT} 已被其他程序占用，无法启动 {APP}。")
            return 1

    if not app_ready():
        threading.Thread(target=run_server, name="vocab-server", daemon=True).start()
        for _ in range(240):
            if app_ready():
                break
            time.sleep(0.1)
        else:
            message(f"{APP} 后端启动失败。\n\n日志：{data_root() / 'app.log'}")
            return 1

    try:
        import webview
        screens = webview.screens
        screen_w = screens[0].width if screens else 1536
        screen_h = screens[0].height if screens else 864
        win_w = max(1040, min(1440, screen_w - 48))
        win_h = max(680, min(900, screen_h - 48))
        api = WindowApi()
        window = webview.create_window(
            APP,
            URL,
            width=win_w,
            height=win_h,
            min_size=(1040, 680),
            confirm_close=False,
            background_color="#0c1511",
            frameless=True,
            easy_drag=False,
            shadow=False,
            js_api=api,
        )
        api._window = window
        window.events.shown += lambda: threading.Timer(0.2, apply_rounded_corners).start()
        window.events.closing += lambda: stop_server()
        window.events.closed += lambda: threading.Timer(0.3, lambda: os._exit(0)).start()
        log(f"opening frameless desktop window {APP} 0.0.2")
        webview.start(debug=False, private_mode=False)
        log("window closed")
        return 0
    except Exception:
        detail = traceback.format_exc()
        log("WEBVIEW ERROR\n" + detail)
        message(f"{APP} 窗口启动失败：\n\n{detail[-1200:]}\n\n日志：{data_root() / 'app.log'}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
