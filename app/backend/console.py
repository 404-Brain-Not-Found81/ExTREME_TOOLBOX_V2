import os
import ctypes
from ctypes import wintypes


def hide_launcher_console() -> bool:
    """Hide a dedicated classic console; never hide an unrelated shared terminal."""
    if os.name != "nt" or os.environ.get("EXTREME_BATCH_LAUNCH") != "1":
        return False
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    user = ctypes.WinDLL("user32", use_last_error=True)
    kernel.GetConsoleWindow.restype = wintypes.HWND
    kernel.GetConsoleProcessList.argtypes = (ctypes.POINTER(wintypes.DWORD), wintypes.DWORD)
    kernel.GetConsoleProcessList.restype = wintypes.DWORD
    user.IsWindowVisible.argtypes = (wintypes.HWND,)
    user.IsWindowVisible.restype = wintypes.BOOL
    user.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
    user.ShowWindow.restype = wintypes.BOOL
    pids = (wintypes.DWORD * 16)()
    count = kernel.GetConsoleProcessList(pids, len(pids))
    hwnd = kernel.GetConsoleWindow()
    # The Windows Python launcher may add a third process (cmd + launcher + Python).
    if hwnd and 0 < count <= 3 and user.IsWindowVisible(hwnd):
        user.ShowWindow(hwnd, 0)  # SW_HIDE
        return True
    return False
