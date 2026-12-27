import ctypes
import os
import signal
import sys
import time

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

def find_faltu_pids():
    found = []
    
    # Callback for EnumWindows
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    
    def enum_cb(hwnd, lparam):
        length = user32.GetWindowTextLengthW(hwnd)
        if length > 0:
            buff = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buff, length + 1)
            title = buff.value
            if any(key in title for key in ["FALTU Cutie Robot", "FALTU Anime Companion", "Daily Updates", "FALTU Dashboard"]):
                pid = ctypes.c_ulong()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                found.append((hwnd, pid.value, title))
        return True

    cb = WNDENUMPROC(enum_cb)
    user32.EnumWindows(cb, 0)
    return found

if __name__ == "__main__":
    current_pid = os.getpid()
    windows = find_faltu_pids()
    print(f"Found {len(windows)} FALTU window(s):")
    
    pids_to_kill = set()
    for hwnd, pid, title in windows:
        print(f" - HWND: {hwnd}, PID: {pid}, Title: '{title}'")
        if pid != current_pid:
            pids_to_kill.add(pid)
            # Try posting WM_CLOSE to window first
            user32.PostMessageW(hwnd, 0x0010, 0, 0) # WM_CLOSE
    
    time.sleep(0.5)
    # Force kill any lingering duplicate process
    for pid in pids_to_kill:
        try:
            handle = kernel32.OpenProcess(1, False, pid) # PROCESS_TERMINATE = 1
            if handle:
                kernel32.TerminateProcess(handle, 0)
                kernel32.CloseHandle(handle)
                print(f"Terminated PID: {pid}")
        except Exception as e:
            print(f"Could not kill PID {pid}: {e}")
    
    print("Cleanup complete!")

