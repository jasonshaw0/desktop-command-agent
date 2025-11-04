import time
from typing import Literal

from ..computer import Computer, EnvState

# External deps: pyautogui for input, mss for screenshots
import pyautogui
import mss


# Map generic key names to pyautogui names
PYAUTOGUI_KEY_MAP = {
    "backspace": "backspace",
    "tab": "tab",
    "return": "enter",
    "enter": "enter",
    "shift": "shift",
    "control": "ctrl",
    "alt": "alt",
    "escape": "esc",
    "space": "space",
    "pageup": "pageup",
    "pagedown": "pagedown",
    "end": "end",
    "home": "home",
    "left": "left",
    "up": "up",
    "right": "right",
    "down": "down",
    "insert": "insert",
    "delete": "delete",
    "semicolon": ";",
    "equals": "=",
    "f1": "f1",
    "f2": "f2",
    "f3": "f3",
    "f4": "f4",
    "f5": "f5",
    "f6": "f6",
    "f7": "f7",
    "f8": "f8",
    "f9": "f9",
    "f10": "f10",
    "f11": "f11",
    "f12": "f12",
    # Meta/Command/Windows
    "command": "win",
    "meta": "win",
}


class ScreenComputer(Computer):
    """Controls the OS desktop using pyautogui and captures screen via mss."""

    def __init__(self, screen_size: tuple[int, int] | None = None):
        self._sct = mss.mss()
        if screen_size is None:
            w, h = pyautogui.size()
            self._screen_size = (int(w), int(h))
        else:
            self._screen_size = screen_size

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            self._sct.close()
        except Exception:
            pass

    def screen_size(self) -> tuple[int, int]:
        try:
            w, h = pyautogui.size()
            return int(w), int(h)
        except Exception:
            return self._screen_size

    def open_web_browser(self) -> EnvState:
        return self.current_state()

    def click_at(self, x: int, y: int) -> EnvState:
        pyautogui.moveTo(x, y)
        pyautogui.click()
        return self.current_state()

    def hover_at(self, x: int, y: int) -> EnvState:
        pyautogui.moveTo(x, y)
        return self.current_state()

    def type_text_at(
        self,
        x: int,
        y: int,
        text: str,
        press_enter: bool,
        clear_before_typing: bool,
    ) -> EnvState:
        pyautogui.moveTo(x, y)
        pyautogui.click()
        if clear_before_typing:
            try:
                pyautogui.hotkey("ctrl", "a")
                pyautogui.press("delete")
            except Exception:
                pass
        try:
            interval_ms = int(os.environ.get("SCREEN_TYPE_INTERVAL_MS", "0"))
        except Exception:
            interval_ms = 0
        interval = max(0.0, interval_ms / 1000.0)
        pyautogui.typewrite(text, interval=interval)
        if press_enter:
            pyautogui.press("enter")
        return self.current_state()

    def scroll_document(self, direction: Literal["up", "down", "left", "right"]) -> EnvState:
        amount = 500
        if direction == "up":
            pyautogui.scroll(amount)
        elif direction == "down":
            pyautogui.scroll(-amount)
        elif direction == "left":
            try:
                pyautogui.hscroll(-amount)
            except Exception:
                pass
        elif direction == "right":
            try:
                pyautogui.hscroll(amount)
            except Exception:
                pass
        else:
            raise ValueError("Unsupported direction: ", direction)
        return self.current_state()

    def scroll_at(
        self,
        x: int,
        y: int,
        direction: Literal["up", "down", "left", "right"],
        magnitude: int,
    ) -> EnvState:
        pyautogui.moveTo(x, y)
        if direction == "up":
            pyautogui.scroll(abs(magnitude))
        elif direction == "down":
            pyautogui.scroll(-abs(magnitude))
        elif direction == "left":
            try:
                pyautogui.hscroll(-abs(magnitude))
            except Exception:
                pass
        elif direction == "right":
            try:
                pyautogui.hscroll(abs(magnitude))
            except Exception:
                pass
        else:
            raise ValueError("Unsupported direction: ", direction)
        return self.current_state()

    def wait_5_seconds(self) -> EnvState:
        time.sleep(5)
        return self.current_state()

    def go_back(self) -> EnvState:
        # OS-level: no global concept; leave as no-op
        return self.current_state()

    def go_forward(self) -> EnvState:
        return self.current_state()

    def search(self) -> EnvState:
        # Not applicable globally; no-op
        return self.current_state()

    def navigate(self, url: str) -> EnvState:
        # Not applicable globally; no-op
        return self.current_state()

    def key_combination(self, keys: list[str]) -> EnvState:
        # Normalize
        normalized = [PYAUTOGUI_KEY_MAP.get(k.lower(), k.lower()) for k in keys]
        if len(normalized) == 1:
            pyautogui.press(normalized[0])
        else:
            pyautogui.hotkey(*normalized)
        return self.current_state()

    def drag_and_drop(self, x: int, y: int, destination_x: int, destination_y: int) -> EnvState:
        pyautogui.moveTo(x, y)
        pyautogui.mouseDown()
        pyautogui.moveTo(destination_x, destination_y, duration=0.2)
        pyautogui.mouseUp()
        return self.current_state()

    def current_state(self) -> EnvState:
        # Capture primary monitor
        monitor = self._sct.monitors[1] if len(self._sct.monitors) > 1 else self._sct.monitors[0]
        img = self._sct.grab(monitor)
        # Convert to PNG bytes
        # mss raw is BGRA; use PIL if available via pyautogui
        from PIL import Image
        im = Image.frombytes("RGB", (img.width, img.height), img.rgb)
        import io
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        return EnvState(screenshot=buf.getvalue(), url="desktop")

